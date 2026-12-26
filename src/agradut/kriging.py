"""Ordinary Kriging with a Gaussian correlation. Equations 4 to 14 of the paper."""

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize


class Kriging:
    def __init__(self, x, y, seed=0, restarts=5):
        self.x, self.y = np.atleast_2d(x), np.asarray(y, dtype=float)
        dim = self.x.shape[1]
        # NOTE: Search variables are log10(theta) per dimension, then log10(nugget).
        # NOTE: The nugget absorbs CFD mesh noise, which the paper's exact interpolation cannot.
        bounds = [(-3, 2)] * dim + [(-9, -1)]
        rng = np.random.default_rng(seed)
        starts = [np.r_[np.full(dim, -0.5), -5.0]]
        starts += [rng.uniform(*np.transpose(bounds)) for _ in range(restarts)]
        fits = [minimize(self._loss, s, bounds=bounds, method="L-BFGS-B") for s in starts]
        self._solve(min(fits, key=lambda fit: fit.fun).x)

    @staticmethod
    def _correlation(a, b, theta):
        return np.exp(-(((a[:, None] - b[None]) ** 2) * theta).sum(-1))

    def _solve(self, hyper):
        self.hyper, self.theta = hyper, 10 ** hyper[:-1]
        count = len(self.y)
        matrix = self._correlation(self.x, self.x, self.theta)
        self._factor = cho_factor(matrix + 10 ** hyper[-1] * np.eye(count), lower=True)
        self._ones = cho_solve(self._factor, np.ones(count))
        self.mean = self._ones @ self.y / self._ones.sum()
        self._weights = cho_solve(self._factor, self.y - self.mean)
        self.variance = max((self.y - self.mean) @ self._weights / count, 1e-30)

    def _loss(self, hyper):
        try:
            self._solve(hyper)
        except np.linalg.LinAlgError:
            return 1e10
        return 0.5 * len(self.y) * np.log(self.variance) + np.log(np.diag(self._factor[0])).sum()

    def predict(self, x):
        """Predicted value and its standard error."""
        r = self._correlation(np.atleast_2d(x), self.x, self.theta)
        solved = cho_solve(self._factor, r.T)
        spread = 1 - (r.T * solved).sum(0) + (1 - solved.sum(0)) ** 2 / self._ones.sum()
        return self.mean + r @ self._weights, np.sqrt(np.maximum(self.variance * spread, 1e-18))

    def leave_one_out(self):
        """Predict each sample from all the others, keeping theta fixed."""
        out = []
        for i in range(len(self.y)):
            keep = np.arange(len(self.y)) != i
            model = object.__new__(Kriging)
            model.x, model.y = self.x[keep], self.y[keep]
            model._solve(self.hyper)
            out.append(model.predict(self.x[i])[0][0])
        return np.array(out)
