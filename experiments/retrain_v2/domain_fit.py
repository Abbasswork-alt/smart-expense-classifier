"""Rebuild the intermediate domain comparison."""
from experiments.retrain_v2.optimize import fit,evaluate,threadpool_limits,joblib

if __name__=="__main__":
    with threadpool_limits(2),joblib.parallel_backend("threading",n_jobs=1):
        fit("domain")
        evaluate("domain")
