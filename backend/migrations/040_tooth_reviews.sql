CREATE TABLE tooth_reviews (
    stroke_id bigint PRIMARY KEY REFERENCES workshop_strokes(id),
    verifier bigint NOT NULL REFERENCES users(id),
    tooth_number smallint NOT NULL CHECK (tooth_number BETWEEN 1 AND 80),
    finding text NOT NULL CHECK (finding IN ('debris_cleared','tooth_deformed')),
    note text NOT NULL CHECK (length(note) BETWEEN 5 AND 200),
    recorded_at timestamptz NOT NULL DEFAULT now()
);
