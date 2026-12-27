export type UserRole =
  | 'SUPER_ADMIN'
  | 'LABORATORY_ADMIN'
  | 'RESEARCHER'
  | 'LAB_TECHNICIAN'
  | 'VIEWER'

export interface User {
  id: number
  email: string
  full_name: string
  department?: string | null
  phone?: string | null
  is_active: boolean
  role: UserRole
  role_display_name: string
  laboratory_id?: number | null
  laboratory_name?: string | null
  permissions: string[]
  created_at?: string | null
}

export interface Paginated<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export type AppMode = 'live' | 'demo'

export const PARTICLE_CLASSES = ['Sphere', 'Fragment', 'Fibre', 'Film', 'Foam'] as const
export type ParticleClass = (typeof PARTICLE_CLASSES)[number]

export const CLASS_COLORS: Record<string, string> = {
  Background: '#000000',
  Sphere: '#EF4444',
  Fragment: '#3B82F6',
  Fibre: '#EAB308',
  Film: '#22C55E',
  Foam: '#A855F7',
}

export interface ParticleBox {
  id?: number
  particle_index: number
  class_name: string
  class_id: number
  confidence: number
  x1: number
  y1: number
  x2: number
  y2: number
  bbox_area_px: number
  mask_area_px?: number | null
  physical_area_um2?: number | null
  equivalent_diameter_um?: number | null
  segmentation_iou_overlap?: number | null
}

export interface DemoDataset {
  id: number
  sample_code: string
  title: string
  description?: string
  category_focus: string
  source_label: string
  magnification: string
  scale_um_per_px: number | null
  width_px: number
  height_px: number
  original_url: string
  detection_url: string
  mask_url: string
  overlay_url: string
  combined_url: string
  total_particles: number
  precomputed_class_counts: Record<string, number>
  precomputed_pixel_counts: Record<string, number>
  precomputed_area_um2: Record<string, number> | null
  precomputed_boxes: ParticleBox[]
  is_active: boolean
}

export interface DemoResult {
  id: number
  result_code: string
  demo_dataset_id: number
  sample_code: string
  sample_title: string
  category_focus: string
  magnification: string
  scale_um_per_px: number | null
  data_label: string
  mode: 'demo'
  status: string
  total_particles: number
  class_counts: Record<string, number>
  pixel_counts: Record<string, number>
  area_um2: Record<string, number> | null
  boxes: ParticleBox[]
  avg_confidence: number | null
  processing_time_ms: number
  notes?: string
  executed_by_name?: string
  original_url: string
  detection_url: string
  mask_url: string
  overlay_url: string
  combined_url: string
  created_at: string
}

export interface ModelConfig {
  id: number
  name: string
  task_type: 'detection' | 'segmentation'
  architecture: string
  version: string
  weights_path: string | null
  weights_found: boolean
  configuration_status: 'WEIGHTS_FOUND' | 'MODEL NOT CONFIGURED'
  input_size: number
  conf_threshold: number | null
  iou_threshold: number | null
  is_active: boolean
  description?: string
  hyperparameters_json?: Record<string, unknown> | null
}
