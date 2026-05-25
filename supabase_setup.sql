-- CoallyProd Tenant
CREATE TABLE IF NOT EXISTS public.coally_compatibility_percentages (
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    percentage FLOAT,
    PRIMARY KEY (project_id, resume_id)
);

CREATE TABLE IF NOT EXISTS public.coally_project_filters (
    project_id VARCHAR(255) PRIMARY KEY,
    approved_by TEXT,
    opportunity_type VARCHAR(255),
    status VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS public.coally_feedback (
    id SERIAL PRIMARY KEY,
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    feedback VARCHAR(50),
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- Uniandes Tenant
CREATE TABLE IF NOT EXISTS public.uniandes_compatibility_percentages (
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    percentage FLOAT,
    PRIMARY KEY (project_id, resume_id)
);

CREATE TABLE IF NOT EXISTS public.uniandes_project_filters (
    project_id VARCHAR(255) PRIMARY KEY,
    approved_by TEXT,
    opportunity_type VARCHAR(255),
    status VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS public.uniandes_feedback (
    id SERIAL PRIMARY KEY,
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    feedback VARCHAR(50),
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- CoallyMigration Tenant
CREATE TABLE IF NOT EXISTS public.mig_compatibility_percentages (
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    percentage FLOAT,
    PRIMARY KEY (project_id, resume_id)
);

CREATE TABLE IF NOT EXISTS public.mig_project_filters (
    project_id VARCHAR(255) PRIMARY KEY,
    approved_by TEXT,
    opportunity_type VARCHAR(255),
    status VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS public.mig_feedback (
    id SERIAL PRIMARY KEY,
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    feedback VARCHAR(50),
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- Laureate Tenant
CREATE TABLE IF NOT EXISTS public.laureate_compatibility_percentages (
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    percentage FLOAT,
    PRIMARY KEY (project_id, resume_id)
);

CREATE TABLE IF NOT EXISTS public.laureate_project_filters (
    project_id VARCHAR(255) PRIMARY KEY,
    approved_by TEXT,
    opportunity_type VARCHAR(255),
    status VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS public.laureate_feedback (
    id SERIAL PRIMARY KEY,
    project_id VARCHAR(255),
    resume_id VARCHAR(255),
    feedback VARCHAR(50),
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
