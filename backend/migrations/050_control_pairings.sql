ALTER TABLE teaching_combs
    DROP CONSTRAINT teaching_combs_state_check,
    ADD CONSTRAINT teaching_combs_state_check
    CHECK (state IN ('rack','loaned','held','retest','returnable','retired','control'));

CREATE TABLE control_pairings (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    loan_id bigint NOT NULL REFERENCES teaching_loans(id),
    control_comb_code text NOT NULL REFERENCES teaching_combs(code),
    test_fiber_code text NOT NULL REFERENCES fiber_locks(code),
    control_fiber_code text NOT NULL REFERENCES fiber_locks(code),
    reference_rows jsonb NOT NULL,
    state text NOT NULL DEFAULT 'open'
        CHECK (state IN ('open','test_passed','control_failed','test_failed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    closed_at timestamptz,
    CHECK (test_fiber_code <> control_fiber_code),
    CHECK ((state='open') = (closed_at IS NULL))
);
-- A comb can only serve one open pairing at a time: first registration wins.
CREATE UNIQUE INDEX one_open_pairing_per_loan ON control_pairings(loan_id) WHERE state='open';
CREATE UNIQUE INDEX one_open_pairing_per_control_comb
    ON control_pairings(control_comb_code) WHERE state='open';

CREATE TABLE control_strokes (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pairing_id bigint NOT NULL REFERENCES control_pairings(id),
    role text NOT NULL CHECK (role IN ('test','control')),
    fiber_code text NOT NULL REFERENCES fiber_locks(code),
    force_newtons double precision[] NOT NULL,
    job_id bigint UNIQUE REFERENCES jobs(id),
    state text NOT NULL DEFAULT 'pending'
        CHECK (state IN ('pending','queued','nominal','flagged','blocked')),
    distance_squared double precision CHECK (distance_squared >= 0),
    distance_limit double precision CHECK (distance_limit > 0),
    feature_digest text,
    UNIQUE (pairing_id, role),
    CHECK (array_length(force_newtons,1)=8 AND cardinality(force_newtons)=8),
    CHECK (array_position(force_newtons,NULL) IS NULL),
    CHECK (0 <= ALL(force_newtons) AND 30 >= ALL(force_newtons))
);
