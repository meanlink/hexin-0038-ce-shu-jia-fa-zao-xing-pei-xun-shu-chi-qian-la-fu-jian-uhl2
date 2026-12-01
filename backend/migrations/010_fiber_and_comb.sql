CREATE TABLE teaching_combs (
    code text PRIMARY KEY,
    alias text NOT NULL,
    teeth smallint NOT NULL CHECK (teeth BETWEEN 6 AND 80),
    profile text NOT NULL CHECK (profile IN ('wide','fine')),
    state text NOT NULL DEFAULT 'rack' CHECK (state IN ('rack','loaned','held','retest','returnable','retired'))
);
CREATE TABLE fiber_locks (
    code text PRIMARY KEY,
    lot text NOT NULL,
    fiber_type text NOT NULL CHECK (fiber_type IN ('straight','wave')),
    nominal_length_mm smallint NOT NULL CHECK (nominal_length_mm BETWEEN 150 AND 400)
);
