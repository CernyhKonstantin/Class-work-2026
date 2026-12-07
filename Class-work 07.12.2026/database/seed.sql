-- Seed data for Cloud LMS development & testing
-- Password for all seeded users below is: Password123!
-- Precomputed bcrypt hash for 'Password123!'

INSERT INTO users (id, email, full_name, password_hash, role, mfa_enabled)
VALUES
    ('11111111-1111-1111-1111-111111111111', 'admin@cloud-lms.local', 'System Administrator', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'admin', TRUE),
    ('22222222-2222-2222-2222-222222222222', 'instructor@cloud-lms.local', 'Dr. Elena Rostova', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'instructor', TRUE),
    ('33333333-3333-3333-3333-333333333333', 'student@cloud-lms.local', 'Max Mustermann', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'student', FALSE)
ON CONFLICT (email) DO NOTHING;

INSERT INTO courses (id, title, description, instructor_id, is_published)
VALUES
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Cloud Computing Fundamentals', 'Service models (IaaS, PaaS, SaaS), deployment models, containers, storage, and observability.', '22222222-2222-2222-2222-222222222222', TRUE),
    ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', 'Distributed Systems & Reliability', 'Fault tolerance, replication, backups, and SLA/SLO engineering.', '22222222-2222-2222-2222-222222222222', TRUE)
ON CONFLICT (id) DO NOTHING;

INSERT INTO lessons (id, course_id, title, content_markdown, storage_object_key, position)
VALUES
    ('cccccccc-cccc-cccc-cccc-ccccccccccc1', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Cloud Service & Deployment Models', '# Cloud Service Models
Compare IaaS, PaaS, and SaaS and evaluate hybrid cloud trade-offs.', 'courses/cloud-101/module-1-slides.pdf', 1),
    ('cccccccc-cccc-cccc-cccc-ccccccccccc2', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Object Storage & Monitoring', '# Storage & Observability
Using pre-signed URLs for S3 buckets and Prometheus metrics for API health.', 'courses/cloud-101/module-2-lecture.mp4', 2)
ON CONFLICT (id) DO NOTHING;

INSERT INTO enrollments (user_id, course_id, status)
VALUES
    ('33333333-3333-3333-3333-333333333333', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'active')
ON CONFLICT (user_id, course_id) DO NOTHING;
