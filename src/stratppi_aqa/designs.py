"""Sampling designs.

PaperDesign follows Section 5.2 of the paper: labels are drawn without replacement from the
labeled rows of a fixed pool, and every pool row not drawn is unlabeled data. The truth is not
available under this design, so it serves widths only.

SuperpopulationDesign treats one system's labeled rows as the population, so the target (their
mean label) is known: labeled rows and unlabeled scores are drawn with replacement, inside each
stratum for StratPPI, matching the i.i.d. sampling model of the paper's theory.
"""
import numpy as np

from . import estimators, strata


class PaperDesign:
    def __init__(self, y, f, k):
        self.y = np.asarray(y, dtype=float)
        self.f = np.asarray(f, dtype=float)
        self.k = k
        self.cuts = strata.quantile_cuts(self.f, k)
        self.stratum = strata.assign(self.f, self.cuts)
        self.weights = np.bincount(self.stratum, minlength=k) / len(self.f)
        self.labeled = np.flatnonzero(~np.isnan(self.y))
        self.labeled_by_stratum = [self.labeled[self.stratum[self.labeled] == j] for j in range(k)]
        self.unlabeled_by_stratum = [np.flatnonzero(np.isnan(self.y) & (self.stratum == j)) for j in range(k)]
        self.capacity = np.array([len(ix) for ix in self.labeled_by_stratum])
        self.sigma = strata.heuristic_sigma(self.f, self.stratum, k)

    def allocation(self, n, scheme, minimum):
        rho = strata.shares(self.weights, None if scheme == "proportional" else self.sigma)
        return strata.integer_allocation(n, rho, capacity=self.capacity, minimum=minimum)

    def srs_trial(self, rng, n, alpha):
        drawn = rng.choice(self.labeled, size=n, replace=False)
        mask = np.ones(len(self.f), dtype=bool)
        mask[drawn] = False
        y, f, fu = self.y[drawn], self.f[drawn], self.f[mask]
        return estimators.classical(y, alpha), estimators.ppi_plus_plus(y, f, fu, alpha)

    def stratified_sample(self, rng, alloc):
        ys, fs, fus = [], [], []
        for j in range(self.k):
            lab = self.labeled_by_stratum[j]
            pick = rng.choice(len(lab), size=int(alloc[j]), replace=False)
            keep = np.ones(len(lab), dtype=bool)
            keep[pick] = False
            ys.append(self.y[lab[pick]])
            fs.append(self.f[lab[pick]])
            fus.append(np.concatenate([self.f[self.unlabeled_by_stratum[j]], self.f[lab[keep]]]))
        return ys, fs, fus


class SuperpopulationDesign:
    def __init__(self, y, f, k, unlabeled_total):
        y = np.asarray(y, dtype=float)
        keep = ~np.isnan(y)
        self.y = y[keep]
        self.f = np.asarray(f, dtype=float)[keep]
        self.truth = float(self.y.mean())
        self.k = k
        self.unlabeled_total = unlabeled_total
        self.cuts = strata.quantile_cuts(self.f, k)
        self.stratum = strata.assign(self.f, self.cuts)
        self.weights = np.bincount(self.stratum, minlength=k) / len(self.f)
        self.members = [np.flatnonzero(self.stratum == j) for j in range(k)]
        self.sigma = strata.heuristic_sigma(self.f, self.stratum, k)

    def allocation(self, n, scheme, minimum):
        rho = strata.shares(self.weights, None if scheme == "proportional" else self.sigma)
        return strata.integer_allocation(n, rho, minimum=minimum)

    def unlabeled_allocation(self, n):
        return strata.integer_allocation(self.unlabeled_total - n, self.weights, minimum=1)

    def srs_sample(self, rng, n):
        lab = rng.integers(0, len(self.y), size=n)
        unl = rng.integers(0, len(self.y), size=self.unlabeled_total - n)
        return self.y[lab], self.f[lab], self.f[unl]

    def stratified_sample(self, rng, alloc, unlabeled_alloc):
        ys, fs, fus = [], [], []
        for j in range(self.k):
            m = self.members[j]
            lab = m[rng.integers(0, len(m), size=int(alloc[j]))]
            unl = m[rng.integers(0, len(m), size=int(unlabeled_alloc[j]))]
            ys.append(self.y[lab])
            fs.append(self.f[lab])
            fus.append(self.f[unl])
        return ys, fs, fus
