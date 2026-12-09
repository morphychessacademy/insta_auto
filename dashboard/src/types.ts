export interface QualityCheckItem {
  passed: boolean;
  detail: string;
}

export interface PostRecord {
  post_uid: string;
  category: string;
  template_code: string;
  template_name: string;
  topic_key: string;
  headline: string;
  subheadline: string;
  caption: string;
  hashtags: string[];
  hashtags_text: string;
  image_repo_path: string;
  image_public_url: string | null;
  chess_verification: {
    fen: string;
    side_to_move: string;
    difficulty?: string;
    theme?: string;
    best_move_san?: string;
    mistake_move_san?: string;
    eval_cp?: number | null;
    mate_in?: number | null;
    engine?: string;
  } | null;
  quality_report: {
    passed: boolean;
    score: number;
    checks: Record<string, QualityCheckItem>;
    failures: string[];
  };
  status: string;
  generation_source: string;
  created_at_utc: string;
  created_at_ist: string;
  created_date_ist: string;
  ig_media_id: string | null;
  ig_permalink: string | null;
}

export interface PublicationAttempt {
  post_uid: string;
  category?: string;
  template_code?: string;
  headline?: string;
  api_mode?: string;
  host_mode?: string;
  image_public_url?: string;
  container_id?: string | null;
  ig_media_id?: string | null;
  permalink?: string | null;
  status: string;
  published_at_utc?: string | null;
  attempted_at_utc: string;
  error_message?: string | null;
}

export interface PublishingState {
  last_run_utc: string | null;
  last_run_ist: string | null;
  last_generated_date_ist: string | null;
  last_generated_post_uid: string | null;
  last_published_post_uid: string | null;
  last_published_at_utc: string | null;
  last_status: string;
  consecutive_failures: number;
  pending_publish_uids: string[];
  token_status: string;
  last_error: string | null;
}

export interface AnalyticsRecord {
  post_uid: string;
  ig_media_id: string;
  category: string;
  template_code: string;
  headline: string;
  reach: number | null;
  views: number | null;
  likes: number | null;
  comments: number | null;
  shares: number | null;
  saved: number | null;
  engagement_rate: number | null;
  fetched_at_utc: string;
}

export interface AnalyticsData {
  last_synced_utc: string | null;
  records: AnalyticsRecord[];
  category_totals: Record<
    string,
    { posts: number; reach: number; views: number; likes: number; saved: number }
  >;
}

export interface LogEntry {
  timestamp_utc: string;
  level: string;
  stage: string;
  post_uid?: string | null;
  message: string;
  details?: Record<string, unknown>;
}

export interface SettingsData {
  brand: {
    brand_name: string;
    website_url: string;
    instagram_handle: string;
    primary_navy: string;
    secondary_blue: string;
    accent_gold: string;
    tagline_top: string;
    tagline_footer: string;
  };
  automation: {
    enabled: boolean;
    publish_mode_default: boolean;
    timezone: string;
    posting_time_ist: string;
    cron_utc: string;
    topic_cooldown_days: number;
    max_publish_retries: number;
    category_weights: Record<string, number>;
  };
  templates: Array<{
    code: string;
    name: string;
    category: string;
    html_filename: string;
    default_cta: string;
    default_footer: string;
    dimensions: string;
  }>;
  authorized_student_achievements: unknown[];
}
