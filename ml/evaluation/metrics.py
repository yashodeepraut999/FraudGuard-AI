import numpy as np
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)


def cutoff(y, p):
    precision, recall, t = precision_recall_curve(y, p)
    return float(
        t[np.argmax((2 * precision * recall / (precision + recall + 1e-12))[:-1])]
    )


def evaluate(y, p, t):
    decisions = np.asarray(p) >= t
    matrix = confusion_matrix(y, decisions, labels=[0, 1])
    tn, fp, fn, tp = matrix.ravel()
    return dict(
        precision=float(precision_score(y, decisions, zero_division=0)),
        recall=float(recall_score(y, decisions)),
        f1=float(f1_score(y, decisions)),
        pr_auc=float(average_precision_score(y, p)),
        roc_auc=float(roc_auc_score(y, p)),
        fpr=float(fp / (fp + tn)),
        fnr=float(fn / (fn + tp)),
        brier=float(brier_score_loss(y, p)),
        matrix=matrix.tolist(),
    )
