CREATE TABLE force_reference (
    code text PRIMARY KEY,
    profile text NOT NULL CHECK (profile IN ('wide','fine')),
    fiber_type text NOT NULL CHECK (fiber_type IN ('straight','wave')),
    force_newtons double precision[] NOT NULL,
    CHECK (array_length(force_newtons,1)=8 AND cardinality(force_newtons)=8),
    CHECK (array_position(force_newtons,NULL) IS NULL),
    CHECK (0 <= ALL(force_newtons) AND 30 >= ALL(force_newtons))
);
CREATE INDEX stroke_reference_profile ON force_reference(profile,fiber_type,code);
