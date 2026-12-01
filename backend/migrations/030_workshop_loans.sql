CREATE TABLE teaching_loans (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    comb_code text NOT NULL REFERENCES teaching_combs(code),
    initial_fiber text NOT NULL REFERENCES fiber_locks(code),
    attendant bigint NOT NULL REFERENCES users(id),
    state text NOT NULL DEFAULT 'active' CHECK (state IN ('active','closed','sent_to_retire')),
    closed_at timestamptz,
    CHECK ((state<>'active')=(closed_at IS NOT NULL))
);
CREATE UNIQUE INDEX one_comb_active_loan ON teaching_loans(comb_code) WHERE state='active';
CREATE TABLE workshop_strokes (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    loan_id bigint NOT NULL REFERENCES teaching_loans(id),
    ordinal smallint NOT NULL CHECK (ordinal BETWEEN 1 AND 6),
    fiber_code text NOT NULL REFERENCES fiber_locks(code),
    force_newtons double precision[] NOT NULL,
    model_rows jsonb NOT NULL,
    job_id bigint NOT NULL UNIQUE REFERENCES jobs(id),
    state text NOT NULL DEFAULT 'queued' CHECK (state IN ('queued','nominal','flagged','blocked')),
    distance_squared double precision CHECK (distance_squared >= 0),
    distance_limit double precision CHECK (distance_limit > 0),
    feature_digest text,
    UNIQUE (loan_id,ordinal),
    CHECK (array_length(force_newtons,1)=8 AND cardinality(force_newtons)=8),
    CHECK (array_position(force_newtons,NULL) IS NULL),
    CHECK (0 <= ALL(force_newtons) AND 30 >= ALL(force_newtons))
);
