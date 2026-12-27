"""MNv4-Conv-M-FPN Semantic Segmentation Architecture with:
- MobileNetV4 Conv-M backbone (Universal Inverted Bottleneck / UIB blocks)
- P2 high-resolution feature extraction (stride 4) for thin fibres & small spheres
- Multi-scale Feature Pyramid Network (P2, P3, P4, P5)
- Boundary-aware auxiliary edge supervision head
- Composite Boundary-Aware Loss (Cross-Entropy + Multi-Class Dice + Edge BCE)

Note: PyTorch is imported lazily so the API server runs cleanly even on
lightweight environments without torch installed. When torch + trained weights
are present, this exact architecture is instantiated and loaded.
"""
from __future__ import annotations


def build_mnv4_conv_m_fpn(num_classes: int = 6):
    """Instantiate the MNv4-Conv-M-FPN + P2 + Boundary-Aware model in PyTorch."""
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    class ConvBNAct(nn.Module):
        def __init__(self, in_c, out_c, k=3, s=1, p=None, g=1, act=True):
            super().__init__()
            if p is None:
                p = k // 2
            self.conv = nn.Conv2d(in_c, out_c, k, s, p, groups=g, bias=False)
            self.bn = nn.BatchNorm2d(out_c)
            self.act = nn.SiLU(inplace=True) if act else nn.Identity()

        def forward(self, x):
            return self.act(self.bn(self.conv(x)))

    class UniversalInvertedBottleneck(nn.Module):
        """MobileNetV4 UIB block supporting optional start/mid depthwise convs."""

        def __init__(self, in_c, out_c, expand_ratio=4, stride=1, start_dw_k=3, mid_dw_k=3):
            super().__init__()
            mid_c = in_c * expand_ratio
            self.use_res = stride == 1 and in_c == out_c
            layers = []
            if start_dw_k:
                layers.append(ConvBNAct(in_c, in_c, k=start_dw_k, s=1, g=in_c))
            layers.append(ConvBNAct(in_c, mid_c, k=1, s=1, p=0))
            if mid_dw_k:
                layers.append(ConvBNAct(mid_c, mid_c, k=mid_dw_k, s=stride, g=mid_c))
            layers.append(ConvBNAct(mid_c, out_c, k=1, s=1, p=0, act=False))
            self.block = nn.Sequential(*layers)

        def forward(self, x):
            out = self.block(x)
            return x + out if self.use_res else out

    class MNv4ConvMEncoder(nn.Module):
        """Multi-scale MobileNetV4-Conv-M encoder emitting P2, P3, P4, P5."""

        def __init__(self):
            super().__init__()
            self.stem = nn.Sequential(
                ConvBNAct(3, 32, k=3, s=2),  # /2
                ConvBNAct(32, 48, k=3, s=1),
            )
            # P2: stride 4 (high-resolution stage for thin fibres & small particles)
            self.stage_p2 = nn.Sequential(
                UniversalInvertedBottleneck(48, 48, expand_ratio=3, stride=2, start_dw_k=3, mid_dw_k=3),
                UniversalInvertedBottleneck(48, 48, expand_ratio=3, stride=1, start_dw_k=3, mid_dw_k=3),
            )
            # P3: stride 8
            self.stage_p3 = nn.Sequential(
                UniversalInvertedBottleneck(48, 96, expand_ratio=4, stride=2, start_dw_k=3, mid_dw_k=5),
                UniversalInvertedBottleneck(96, 96, expand_ratio=4, stride=1, start_dw_k=3, mid_dw_k=3),
                UniversalInvertedBottleneck(96, 96, expand_ratio=4, stride=1, start_dw_k=3, mid_dw_k=3),
            )
            # P4: stride 16
            self.stage_p4 = nn.Sequential(
                UniversalInvertedBottleneck(96, 160, expand_ratio=4, stride=2, start_dw_k=3, mid_dw_k=5),
                UniversalInvertedBottleneck(160, 160, expand_ratio=4, stride=1, start_dw_k=3, mid_dw_k=5),
                UniversalInvertedBottleneck(160, 160, expand_ratio=4, stride=1, start_dw_k=3, mid_dw_k=3),
            )
            # P5: stride 32
            self.stage_p5 = nn.Sequential(
                UniversalInvertedBottleneck(160, 256, expand_ratio=4, stride=2, start_dw_k=3, mid_dw_k=5),
                UniversalInvertedBottleneck(256, 256, expand_ratio=4, stride=1, start_dw_k=3, mid_dw_k=3),
            )

        def forward(self, x):
            x = self.stem(x)
            p2 = self.stage_p2(x)
            p3 = self.stage_p3(p2)
            p4 = self.stage_p4(p3)
            p5 = self.stage_p5(p4)
            return p2, p3, p4, p5

    class MNv4ConvMFPN(nn.Module):
        """Enhanced MNv4-Conv-M-FPN with P2 fusion and boundary-aware auxiliary head."""

        def __init__(self, n_classes: int = 6, fpn_dim: int = 128):
            super().__init__()
            self.architecture_name = "MNv4-Conv-M-FPN (P2 + Boundary-Aware)"
            self.encoder = MNv4ConvMEncoder()

            # Lateral 1x1 projections
            self.lat_p2 = ConvBNAct(48, fpn_dim, k=1, s=1, p=0)
            self.lat_p3 = ConvBNAct(96, fpn_dim, k=1, s=1, p=0)
            self.lat_p4 = ConvBNAct(160, fpn_dim, k=1, s=1, p=0)
            self.lat_p5 = ConvBNAct(256, fpn_dim, k=1, s=1, p=0)

            # Multi-scale FPN refinement
            self.smooth_p2 = ConvBNAct(fpn_dim, fpn_dim, k=3, s=1)
            self.smooth_p3 = ConvBNAct(fpn_dim, fpn_dim, k=3, s=1)
            self.smooth_p4 = ConvBNAct(fpn_dim, fpn_dim, k=3, s=1)

            # Fuse all scales onto P2 high-resolution grid
            self.fusion = nn.Sequential(
                ConvBNAct(fpn_dim * 4, fpn_dim, k=3, s=1),
                nn.Dropout2d(0.1),
                ConvBNAct(fpn_dim, fpn_dim, k=3, s=1),
            )

            # Boundary-aware auxiliary edge head
            self.boundary_head = nn.Sequential(
                ConvBNAct(fpn_dim, 64, k=3, s=1),
                nn.Conv2d(64, 1, kernel_size=1),
            )

            # Final semantic segmentation head modulated by boundary attention
            self.seg_head = nn.Sequential(
                ConvBNAct(fpn_dim + 1, 64, k=3, s=1),
                nn.Conv2d(64, n_classes, kernel_size=1),
            )

        def forward(self, x):
            input_size = x.shape[-2:]
            c2, c3, c4, c5 = self.encoder(x)

            p5 = self.lat_p5(c5)
            p4 = self.smooth_p4(
                self.lat_p4(c4) + F.interpolate(p5, size=c4.shape[-2:], mode="bilinear", align_corners=False)
            )
            p3 = self.smooth_p3(
                self.lat_p3(c3) + F.interpolate(p4, size=c3.shape[-2:], mode="bilinear", align_corners=False)
            )
            p2 = self.smooth_p2(
                self.lat_p2(c2) + F.interpolate(p3, size=c2.shape[-2:], mode="bilinear", align_corners=False)
            )

            target_size = p2.shape[-2:]
            fused = torch.cat(
                [
                    p2,
                    F.interpolate(p3, size=target_size, mode="bilinear", align_corners=False),
                    F.interpolate(p4, size=target_size, mode="bilinear", align_corners=False),
                    F.interpolate(p5, size=target_size, mode="bilinear", align_corners=False),
                ],
                dim=1,
            )
            feat = self.fusion(fused)

            boundary_logits = self.boundary_head(feat)
            boundary_att = torch.sigmoid(boundary_logits)
            seg_input = torch.cat([feat, boundary_att], dim=1)
            seg_logits = self.seg_head(seg_input)

            seg_logits = F.interpolate(seg_logits, size=input_size, mode="bilinear", align_corners=False)
            boundary_logits = F.interpolate(boundary_logits, size=input_size, mode="bilinear", align_corners=False)
            return seg_logits, boundary_logits

    return MNv4ConvMFPN(n_classes=num_classes)


class BoundaryAwareMicroplasticLoss:
    """Composite loss: Cross-Entropy + Multi-Class Dice + Boundary Edge BCE."""

    def __init__(self, num_classes: int = 6, dice_weight: float = 1.0, boundary_weight: float = 0.5):
        self.num_classes = num_classes
        self.dice_weight = dice_weight
        self.boundary_weight = boundary_weight

    def __call__(self, seg_logits, boundary_logits, target_mask, target_boundary):
        import torch
        import torch.nn.functional as F

        ce_loss = F.cross_entropy(seg_logits, target_mask)

        probs = F.softmax(seg_logits, dim=1)
        target_oh = F.one_hot(target_mask, num_classes=self.num_classes).permute(0, 3, 1, 2).float()
        dims = (0, 2, 3)
        intersection = torch.sum(probs * target_oh, dims)
        cardinality = torch.sum(probs + target_oh, dims)
        dice_loss = 1.0 - torch.mean((2.0 * intersection + 1e-5) / (cardinality + 1e-5))

        boundary_loss = F.binary_cross_entropy_with_logits(
            boundary_logits.squeeze(1), target_boundary.float()
        )
        return ce_loss + self.dice_weight * dice_loss + self.boundary_weight * boundary_loss
