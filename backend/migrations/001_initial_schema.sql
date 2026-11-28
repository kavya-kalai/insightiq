-- ==============================================================================
-- InsightIQ Database Migration: 001_initial_schema.sql
-- Autonomous Data Intelligence & Decision Support Platform
-- Target: PostgreSQL on Supabase (with Row Level Security & DPDP Compliance)
-- ==============================================================================

-- 1. Helper Function: Automatic updated_at timestamp maintenance
CREATE OR REPLACE FUNCTION public.handle_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = timezone('utc'::text, now());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ==============================================================================
-- 2. User Profiles Table (Linked directly to Supabase auth.users)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT NOT NULL,
    full_name TEXT,
    avatar_url TEXT,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- Trigger to create a profile automatically when a user signs up via Supabase Auth
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, email, full_name)
    VALUES (
        NEW.id,
        NEW.email,
        COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name', '')
    )
    ON CONFLICT (id) DO UPDATE
    SET email = EXCLUDED.email,
        full_name = COALESCE(EXCLUDED.full_name, public.profiles.full_name);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

DROP TRIGGER IF EXISTS set_profiles_updated_at ON public.profiles;
CREATE TRIGGER set_profiles_updated_at
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

-- ==============================================================================
-- 3. Projects Table (Workspaces)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

DROP TRIGGER IF EXISTS set_projects_updated_at ON public.projects;
CREATE TRIGGER set_projects_updated_at
    BEFORE UPDATE ON public.projects
    FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

-- ==============================================================================
-- 4. Datasets Table (Metadata & Storage Reference)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    mime_type TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    current_version_id TEXT NOT NULL DEFAULT 'v1_raw',
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

DROP TRIGGER IF EXISTS set_datasets_updated_at ON public.datasets;
CREATE TRIGGER set_datasets_updated_at
    BEFORE UPDATE ON public.datasets
    FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

-- ==============================================================================
-- 5. Dataset Versions Table (Lineage Tracking: v1_raw, v2_cleaned, etc.)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.dataset_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id UUID NOT NULL REFERENCES public.datasets(id) ON DELETE CASCADE,
    version_id TEXT NOT NULL,
    name TEXT NOT NULL,
    row_count INT NOT NULL,
    col_count INT NOT NULL,
    storage_path TEXT,
    parent_version_id TEXT,
    diff_summary JSONB DEFAULT '{}'::jsonb,
    recipes_applied JSONB DEFAULT '[]'::jsonb,
    health_score FLOAT,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    UNIQUE(dataset_id, version_id)
);

-- ==============================================================================
-- 6. Quality Reports Table (0-100 Health Score & Anomaly Records)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.quality_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id UUID NOT NULL REFERENCES public.datasets(id) ON DELETE CASCADE,
    version_id TEXT NOT NULL,
    overall_score FLOAT NOT NULL,
    completeness_score FLOAT NOT NULL,
    uniqueness_score FLOAT NOT NULL,
    validity_score FLOAT NOT NULL,
    uniformity_score FLOAT NOT NULL,
    grade TEXT NOT NULL,
    anomalies JSONB DEFAULT '[]'::jsonb,
    column_profiles JSONB DEFAULT '{}'::jsonb,
    deductions JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    UNIQUE(dataset_id, version_id)
);

-- ==============================================================================
-- 7. Analyses Table (Conversational AI Evidence & Findings History)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id UUID NOT NULL REFERENCES public.datasets(id) ON DELETE CASCADE,
    version_id TEXT NOT NULL,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    operation TEXT NOT NULL,
    intent TEXT,
    result_json JSONB NOT NULL,
    used_fallback BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- ==============================================================================
-- 8. Consent Records Table (DPDP Act 2023 Compliance)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.consent_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    consent_type TEXT NOT NULL, -- e.g. 'data_processing', 'ai_analysis', 'analytics_cookies'
    granted BOOLEAN NOT NULL DEFAULT TRUE,
    ip_address TEXT,
    user_agent TEXT,
    granted_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL,
    revoked_at TIMESTAMPTZ
);

-- ==============================================================================
-- 9. Audit Logs Table (Tamper-evident Security Trail & Access Log)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    action TEXT NOT NULL, -- 'dataset_upload', 'dataset_clean', 'data_export', 'account_delete', 'auth_login'
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    details JSONB DEFAULT '{}'::jsonb,
    ip_address TEXT,
    created_at TIMESTAMPTZ DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- ==============================================================================
-- 10. ROW LEVEL SECURITY (RLS) POLICIES
-- Ensures complete multi-tenant tenant isolation: users only see their own data
-- ==============================================================================

-- Enable RLS across all 8 tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datasets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dataset_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quality_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.consent_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- 10.1 Profiles Policies
CREATE POLICY "Users can view their own profile"
    ON public.profiles FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id);

-- 10.2 Projects Policies
CREATE POLICY "Users can view their own projects"
    ON public.projects FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own projects"
    ON public.projects FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own projects"
    ON public.projects FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own projects"
    ON public.projects FOR DELETE
    USING (auth.uid() = user_id);

-- 10.3 Datasets Policies
CREATE POLICY "Users can view their own datasets"
    ON public.datasets FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own datasets"
    ON public.datasets FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own datasets"
    ON public.datasets FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own datasets"
    ON public.datasets FOR DELETE
    USING (auth.uid() = user_id);

-- 10.4 Dataset Versions Policies (Cascaded through datasets table)
CREATE POLICY "Users can view versions of their own datasets"
    ON public.dataset_versions FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.datasets
            WHERE public.datasets.id = public.dataset_versions.dataset_id
            AND public.datasets.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert versions for their own datasets"
    ON public.dataset_versions FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.datasets
            WHERE public.datasets.id = public.dataset_versions.dataset_id
            AND public.datasets.user_id = auth.uid()
        )
    );

-- 10.5 Quality Reports Policies
CREATE POLICY "Users can view quality reports of their own datasets"
    ON public.quality_reports FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.datasets
            WHERE public.datasets.id = public.quality_reports.dataset_id
            AND public.datasets.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert quality reports for their own datasets"
    ON public.quality_reports FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.datasets
            WHERE public.datasets.id = public.quality_reports.dataset_id
            AND public.datasets.user_id = auth.uid()
        )
    );

-- 10.6 Analyses Policies
CREATE POLICY "Users can view their own analyses"
    ON public.analyses FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own analyses"
    ON public.analyses FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- 10.7 Consent Records Policies
CREATE POLICY "Users can view their own consent records"
    ON public.consent_records FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own consent records"
    ON public.consent_records FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- 10.8 Audit Logs Policies
CREATE POLICY "Users can view their own audit logs"
    ON public.audit_logs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "System and users can insert audit logs"
    ON public.audit_logs FOR INSERT
    WITH CHECK (auth.uid() = user_id OR user_id IS NULL);

-- ==============================================================================
-- 11. SUPABASE STORAGE BUCKET CONFIGURATION
-- Private bucket for uploaded raw and cleaned dataset files
-- ==============================================================================
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'insightiq_datasets',
    'insightiq_datasets',
    FALSE,
    26214400, -- 25 MB in bytes
    ARRAY['text/csv', 'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']
)
ON CONFLICT (id) DO UPDATE
SET public = FALSE,
    file_size_limit = 26214400;

-- Storage RLS: Users can only upload and read files in their own folder (auth.uid()/*)
CREATE POLICY "Users can upload their own dataset files"
    ON storage.objects FOR INSERT
    WITH CHECK (
        bucket_id = 'insightiq_datasets'
        AND (storage.foldername(name))[1] = auth.uid()::text
    );

CREATE POLICY "Users can read their own dataset files"
    ON storage.objects FOR SELECT
    USING (
        bucket_id = 'insightiq_datasets'
        AND (storage.foldername(name))[1] = auth.uid()::text
    );

CREATE POLICY "Users can delete their own dataset files"
    ON storage.objects FOR DELETE
    USING (
        bucket_id = 'insightiq_datasets'
        AND (storage.foldername(name))[1] = auth.uid()::text
    );
