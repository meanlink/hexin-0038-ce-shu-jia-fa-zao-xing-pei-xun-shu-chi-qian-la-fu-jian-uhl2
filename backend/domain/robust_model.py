from hashlib import sha256
import json

import numpy as np
from sklearn.covariance import MinCovDet

from domain import force_features

LIMIT = 14.156


class NarrowReference(ValueError):
    """The physical reference lacks independent variation."""


def score(rows, signal):
    features = np.asarray([force_features.summarize(row["force_newtons"]) for row in rows])
    centered = features - np.mean(features, axis=0)
    if np.linalg.matrix_rank(centered, tol=1e-7) != 3:
        raise NarrowReference("Reference must vary in three independent force features")
    model = MinCovDet(support_fraction=0.8, random_state=38).fit(features)
    if np.linalg.matrix_rank(model.covariance_, tol=1e-10) != 3:
        raise NarrowReference("The robust reference has a singular covariance estimate")
    point = force_features.summarize(signal)
    distance = float(model.mahalanobis([point])[0])
    digest = sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return {"distance_squared": distance, "limit": LIMIT, "reference_hash": digest,
            "features": dict(zip(force_features.FEATURES, point, strict=True))}
