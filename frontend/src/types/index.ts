export type NodeKind =
  | 'requirements'
  | 'budget'
  | 'ai'
  | 'component'
  | 'compat'
  | 'analysis'
  | 'final'
  | 'existing';

export type NodeStatus =
  | 'pending'
  | 'recommended'
  | 'selected'
  | 'compatible'
  | 'incompatible'
  | 'existing'
  | 'reusable'
  | 'warning'
  | 'dependency';

export type ComponentCategory =
  | 'cpu'
  | 'motherboard'
  | 'ram'
  | 'gpu'
  | 'storage'
  | 'psu'
  | 'case'
  | 'cooler';

export interface EmpiricalBenchmark {
  metric: string;
  score: number;
  source: string;
  recorded_at?: string;
}

export interface MLInfluentialFeature {
  feature: string;
  feature_type: string;
  oof_perm_r2_drop_mean: number;
  ridge_coef_signed?: number | null;
}

export interface MLErrorRange {
  oof_mae?: number;
  oof_median_abs_error?: number;
  oof_p80_abs_error?: number;
  oof_p90_abs_error?: number;
  cv_mae?: number;
  basis?: string;
}

export interface MLPrediction {
  metric: string;
  score?: number;
  performanceIndex?: number | null;
  normalizationVersion?: string;
  model?: string;
  status: 'success' | 'unavailable' | 'extrapolation_limit';
  reason?: string;
  reliabilityStatus?: 'SUPPORTED' | 'LIMITED EVIDENCE' | 'OUTSIDE TRAINING RANGE' | 'UNSUPPORTED';
  coverageWarnings?: string[];
  errorRange?: MLErrorRange | null;
  influentialFeatures?: MLInfluentialFeature[];
}

export interface WorkloadScoreSummary {
  overall_performance_score: number | null;
  cpu_performance_index: number | null;
  gpu_performance_index: number | null;
  cpu_predicted_score?: number | null;
  gpu_predicted_score?: number | null;
  cpu_weight: number;
  gpu_weight: number;
  workload_profile: string;
  workload_description?: string;
  scoring_status: string;
  reliability_summary?: string;
  reliability_warnings?: string[];
  score_explanation?: string;
  normalization_version?: string;
  is_relative_index?: boolean;
}

export interface WorkloadComparisonSummary {
  workload_profile: string;
  cpu_weight: number;
  gpu_weight: number;
  normalization_version?: string;
  comparison_status: string;
  current: WorkloadScoreSummary;
  recommended: WorkloadScoreSummary;
  absolute_score_diff: number | null;
  percentage_score_diff: number | null;
  is_relative_index?: boolean;
}

export interface ComponentAlternative {
  id: string;
  name: string;
  brand: string;
  price?: number;
  specs: Record<string, any>;
}

export interface WorkflowNodeData {
  [key: string]: any;
  kind: NodeKind;
  category?: ComponentCategory;
  label: string;
  subtitle?: string;
  description?: string;
  status?: NodeStatus;
  upgrade_role?: 'primary' | 'dependency' | 'retained' | 'optional' | 'unresolved';
  dependency_reason?: string;
  baseline_name?: string;
  price?: number;
  specs?: Record<string, any>;
  componentId?: string;
  seller?: string;
  sourceUrl?: string;
  availability?: string;
  priceBasis?: string;
  lifecycleStatus?: 'ACTIVE' | 'DISCONTINUED' | 'UNKNOWN';
  indianMarketStatus?: 'VERIFIED_INDIAN_LISTING' | 'NO_VERIFIED_INDIAN_LISTING' | 'PENDING_VERIFICATION' | 'UNKNOWN';
  marketStatusNote?: string;
  marketStatusWarning?: string | null;
  empiricalBenchmark?: EmpiricalBenchmark | null;
  mlPrediction?: MLPrediction | null;
  alternatives?: ComponentAlternative[];
  reason?: string;
  checks?: Array<{ pair: string; status: string; reason: string }>;
}

export interface WorkflowSummary {
  total: number;
  budget: number;
  remaining: number;
  status: 'compatible' | 'incompatible' | 'warning' | 'insufficient_budget';
  validationStatus?: string;
  checksCount?: number;
  notes?: string[];
  goal?: string;
  upgradedCategories?: string[];
  primaryCategories?: string[];
  dependentCategories?: string[];
  retainedCategories?: string[];
  unresolvedCategories?: string[];
  upgradeRoles?: Record<string, string>;
  workloadScore?: WorkloadScoreSummary;
  workloadComparison?: WorkloadComparisonSummary;
  deltas?: Record<string, {
    metric: string;
    baselineScore: number;
    upgradeScore: number;
    absoluteDelta: number;
    percentageDelta: number;
  }>;
}

export interface Project {
  id: string;
  mode: 'build' | 'upgrade';
  name: string;
  createdAt: string;
  updatedAt: string;
  inputs: Record<string, any>;
  recommendationSnapshot?: any;
  nodes: any[];
  edges: any[];
  summary: WorkflowSummary;
  componentCount?: number;
}

export interface CatalogSummary {
  components_count: number;
  prices_count: number;
  benchmarks_count: number;
  priced_components_count: number;
  cpu_models_available: boolean;
  gpu_models_available: boolean;
  categories: Record<string, number>;
}

export interface BuildRequest {
  usage: string;
  budget: number;
  include_extra_storage?: boolean;
}

export interface UpgradeRequest {
  existing: Record<string, string>;
  budget: number;
  goal: string;
}

export interface HistoryItem {
  id: string;
  projectId: string;
  mode: string;
  createdAt: string;
  inputs: Record<string, any>;
  summary: WorkflowSummary;
}
