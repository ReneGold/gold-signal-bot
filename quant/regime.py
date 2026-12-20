"""Fixed Gaussian HMM hypothesis. Forward filtering only, reset at gaps."""
import numpy as np


def phases(prices, features, groups):
    # down, neutral, up. Observations in units of previous ATR.
    means = np.array([-.30, 0., .30])
    transition = np.full((3,3), .04)
    np.fill_diagonal(transition, .92)
    result = np.full((len(prices),3), 1/3)
    for i in range(1,len(prices)):
        atr = features[i-1,0]
        if groups[i]!=groups[i-1] or not np.isfinite(atr) or atr<=0:
            continue
        change = np.clip((prices[i,3]-prices[i-1,3])/atr,-5,5)
        likelihood = np.exp(-.5*((change-means)/.65)**2)
        weights = (result[i-1] @ transition)*likelihood
        result[i] = weights/weights.sum()
    return result
