"""
model/train_model.py  ·  v4  (Hybrid TF-IDF + Security Features + Leakage-Safe Split)
=======================================================================================
AI-Based Multilingual SMS Scam Detection System for Kathmandu

WHAT IS NEW IN v3
─────────────────
[HYBRID]  TF-IDF vectors + 17 engineered cybersecurity features combined
          via scipy.sparse.hstack before being fed to the classifier.
          The model therefore learns COMBINATIONS of signals (e.g. "paisa"
          + refund context = Legit) rather than single keywords.

[GRID]    GridSearchCV over C and class_weight for Logistic Regression on
          the scam-detection task to find optimal hyperparameters.

[PLOTS]   Saves: confusion matrix, ROC curve, Precision-Recall curve,
          learning curve, and feature importance bar chart.

[CV]      5-fold Stratified cross-validation for every task.

[FP FIX]  `refund_complaint_score` is a security feature that carries a
          NEGATIVE coefficient after training, so messages like
          "maile deko paisa firta deu" get pulled toward Legit even though
          they contain the word "paisa".

WHAT IS NEW IN v4
─────────────────
[DATASET] The dataset was expanded from 138 to 608 rows using template-based
          synthetic generation grounded in real reported Kathmandu SMS-scam
          patterns (see DATASET_METHODOLOGY.md). This fixed two structural
          weaknesses: scam_type classes at 8-14 samples each, and
          risk_level=Medium at only 4 samples in the whole dataset.

[LEAKAGE] Slot-filled synthetic variants of the same template are lexically
          near-duplicates. A plain row-level train/test split could put two
          variants of one template on opposite sides of the split, letting
          the model be partly "tested" on data it effectively already saw —
          inflating reported accuracy without reflecting real
          generalisation. Every row now carries a `template_id` (real rows
          each get their own singleton group, so this is fully backward
          compatible with the original 138-row dataset). The train/test
          split and every cross-validation / GridSearchCV / learning-curve
          step now operate at the TEMPLATE-GROUP level via
          `group_train_test_split()` and `StratifiedGroupKFold`, so no
          template straddles the train/test boundary or a CV fold boundary.
"""

import os
import sys
import pickle
import random
import warnings

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import scipy.sparse as sp

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import (
    train_test_split, StratifiedKFold, StratifiedGroupKFold, cross_val_score,
    GridSearchCV, learning_curve,
)
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    classification_report, confusion_matrix,
    roc_curve, auc, precision_recall_curve, average_precision_score,
)
from sklearn.preprocessing import LabelEncoder
from sklearn.pipeline import Pipeline

warnings.filterwarnings('ignore')

ROOT      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, 'model')
DATA_PATH = os.path.join(ROOT, 'data', 'sms_dataset.csv')
sys.path.insert(0, ROOT)
os.makedirs(MODEL_DIR, exist_ok=True)

from utils.preprocessing import preprocess
from utils.security_features import extract_security_features, feature_names


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _sep(title=''):
    print(f"\n{'='*66}")
    if title:
        print(f"  {title}")
        print(f"{'='*66}")


def _apply_preprocess(series: pd.Series) -> pd.Series:
    return series.fillna('').apply(preprocess)


def _build_tfidf() -> TfidfVectorizer:
    return TfidfVectorizer(
        analyzer='word',
        ngram_range=(1, 2),
        max_features=8000,
        sublinear_tf=True,
        min_df=1,
    )


def _extract_sec_matrix(raw_series: pd.Series) -> np.ndarray:
    """Convert a Series of raw SMS texts into a (N, 17) security-feature matrix."""
    rows = [list(extract_security_features(txt).values()) for txt in raw_series]
    return np.array(rows, dtype=float)


def _combine(tfidf_matrix, sec_matrix: np.ndarray):
    """Stack TF-IDF sparse matrix and dense security features horizontally."""
    return sp.hstack([tfidf_matrix, sp.csr_matrix(sec_matrix)])


# ─── Group-aware, leakage-safe splitting ──────────────────────────────────────
#
# v4 dataset expansion generates many synthetic SMS from a shared pool of
# ~170 hand-written templates (slot-filled with different bank names, phone
# numbers, amounts, etc.). Two renderings of the SAME template are nearly
# identical text. If a plain row-level train_test_split happened to put one
# rendering in train and another in test, the test score would be inflated
# by memorisation rather than genuine generalisation.
#
# Fix: every row carries a `template_id` (real rows each get their own
# unique id, so they behave exactly as before — this is fully backward
# compatible with datasets that predate this column). We split at the
# TEMPLATE level, not the row level, and use StratifiedGroupKFold instead of
# StratifiedKFold for every CV/GridSearch/learning-curve step, so no fold
# boundary crosses a template either.

def _ensure_template_id(df: pd.DataFrame) -> pd.DataFrame:
    """Backward compatibility: older dataset versions won't have a
    template_id column. Give every row its own singleton group so the
    grouped split degenerates to a normal row-level split in that case."""
    if 'template_id' not in df.columns:
        df = df.copy()
        df['template_id'] = [f'row_{i}' for i in df.index]
    return df


def group_train_test_split(raw: pd.Series, y: pd.Series, groups: pd.Series,
                            test_size: float = 0.2, seed: int = 42):
    """Stratified split at the group (template) level: every row belonging
    to a given template lands entirely in train or entirely in test.

    A plain "20% of groups" split can miss the target row-level test_size
    badly when group sizes vary a lot (a handful of ~10-row synthetic
    templates next to dozens of 1-row real-message groups) — e.g. it can
    silently shrink a 5-class test set down to a dozen rows. To keep test
    sets a representative size, this does a *greedy, per-class* group
    packing: for each class, shuffle its groups and keep adding whole
    groups to the test side until that class's row target (~test_size of
    its rows) is reached, then everything else goes to train. This keeps
    both properties that matter: (1) no template straddles the split, and
    (2) the test set size stays close to the requested fraction.
    """
    rng = random.Random(seed)
    frame = pd.DataFrame({'raw': raw.values, 'y': y.values, 'group': groups.values})

    test_mask = np.zeros(len(frame), dtype=bool)
    for _, sub in frame.groupby('y'):
        group_sizes = sub.groupby('group').size()
        group_ids = list(group_sizes.index)
        rng.shuffle(group_ids)
        target = round(len(sub) * test_size)
        chosen, running = set(), 0
        for gid in group_ids:
            if running >= target:
                break
            chosen.add(gid)
            running += int(group_sizes[gid])
        test_mask |= frame['group'].isin(chosen).values & (frame['y'] == sub['y'].iloc[0]).values

    train_mask = ~test_mask
    raw_tr = pd.Series(frame['raw'].values[train_mask], index=raw.index[train_mask])
    raw_te = pd.Series(frame['raw'].values[test_mask], index=raw.index[test_mask])
    y_tr   = pd.Series(frame['y'].values[train_mask], index=y.index[train_mask])
    y_te   = pd.Series(frame['y'].values[test_mask], index=y.index[test_mask])
    groups_tr = frame['group'].values[train_mask]
    return raw_tr, raw_te, y_tr, y_te, groups_tr


# ─── Evaluation plots ─────────────────────────────────────────────────────────

def _plot_confusion(y_test, y_pred, class_names, task_name, model_name):
    cm     = confusion_matrix(y_test, y_pred)
    labels = class_names
    n      = len(labels)
    fig, ax = plt.subplots(figsize=(max(5, n * 1.8), max(4, n * 1.5)))
    im = ax.imshow(cm, cmap='Blues')
    plt.colorbar(im, ax=ax)
    ax.set_xticks(range(n)); ax.set_yticks(range(n))
    ax.set_xticklabels(labels, rotation=30, ha='right', fontsize=9)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel('Predicted', fontsize=11)
    ax.set_ylabel('Actual', fontsize=11)
    ax.set_title(f'Confusion Matrix — {task_name}\n({model_name})', fontsize=11)
    thresh = cm.max() / 2.0
    for i in range(n):
        for j in range(n):
            ax.text(j, i, str(cm[i, j]),
                    ha='center', va='center',
                    color='white' if cm[i, j] > thresh else 'black',
                    fontsize=11)
    plt.tight_layout()
    path = os.path.join(MODEL_DIR, f'plot_confusion_{task_name.replace(" ","_").lower()}.png')
    plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")


def _plot_roc(y_test, y_prob, task_name):
    """ROC curve — binary classification only."""
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    roc_auc     = auc(fpr, tpr)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(fpr, tpr, color='#2563eb', lw=2, label=f'AUC = {roc_auc:.3f}')
    ax.plot([0, 1], [0, 1], '--', color='gray', lw=1)
    ax.set_xlabel('False Positive Rate'); ax.set_ylabel('True Positive Rate')
    ax.set_title(f'ROC Curve — {task_name}'); ax.legend(loc='lower right')
    plt.tight_layout()
    path = os.path.join(MODEL_DIR, f'plot_roc_{task_name.replace(" ","_").lower()}.png')
    plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")
    return roc_auc


def _plot_pr(y_test, y_prob, task_name):
    """Precision-Recall curve — binary classification only."""
    prec, rec, _ = precision_recall_curve(y_test, y_prob)
    ap           = average_precision_score(y_test, y_prob)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(rec, prec, color='#7c3aed', lw=2, label=f'AP = {ap:.3f}')
    ax.set_xlabel('Recall'); ax.set_ylabel('Precision')
    ax.set_title(f'Precision-Recall Curve — {task_name}'); ax.legend()
    plt.tight_layout()
    path = os.path.join(MODEL_DIR, f'plot_pr_{task_name.replace(" ","_").lower()}.png')
    plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")


def _plot_learning_curve(estimator, X, y, task_name, cv=None, groups=None):
    """Learning curve showing train vs CV score as dataset grows."""
    if cv is None:
        cv = StratifiedKFold(5, shuffle=True, random_state=42)
    train_sizes, train_scores, cv_scores = learning_curve(
        estimator, X, y, groups=groups,
        cv=cv,
        scoring='f1_weighted',
        train_sizes=np.linspace(0.2, 1.0, 8),
        n_jobs=-1,
    )
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(train_sizes, train_scores.mean(1), 'o-', color='#2563eb', label='Train F1')
    ax.fill_between(train_sizes,
                    train_scores.mean(1) - train_scores.std(1),
                    train_scores.mean(1) + train_scores.std(1),
                    alpha=0.15, color='#2563eb')
    ax.plot(train_sizes, cv_scores.mean(1), 's--', color='#ef4444', label='CV F1')
    ax.fill_between(train_sizes,
                    cv_scores.mean(1) - cv_scores.std(1),
                    cv_scores.mean(1) + cv_scores.std(1),
                    alpha=0.15, color='#ef4444')
    ax.set_xlabel('Training samples'); ax.set_ylabel('F1 Score (weighted)')
    ax.set_title(f'Learning Curve — {task_name}'); ax.legend(); ax.set_ylim(0, 1.05)
    plt.tight_layout()
    path = os.path.join(MODEL_DIR, f'plot_learning_{task_name.replace(" ","_").lower()}.png')
    plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")


def _plot_feature_importance(model, tfidf_vec, task_name, top_n=20):
    """Bar chart of top positive and negative LR coefficients (Scam class)."""
    if not hasattr(model, 'coef_'):
        return

    # For binary LR there is one coefficient vector
    coef = model.coef_[0] if model.coef_.ndim == 2 and model.coef_.shape[0] == 1 else model.coef_[0]

    # TF-IDF feature names + security feature names
    tfidf_names = list(tfidf_vec.get_feature_names_out())
    sec_names   = feature_names()
    all_names   = tfidf_names + sec_names

    if len(all_names) != len(coef):
        return  # shape mismatch — skip safely

    pairs = sorted(zip(coef, all_names), reverse=True)
    top_pos = pairs[:top_n]
    top_neg = pairs[-top_n:][::-1]

    selected  = top_pos + top_neg
    vals      = [p[0] for p in selected]
    lbls      = [p[1] for p in selected]
    colors    = ['#ef4444' if v > 0 else '#22c55e' for v in vals]

    fig, ax = plt.subplots(figsize=(9, max(6, len(selected) * 0.32)))
    bars = ax.barh(range(len(vals)), vals, color=colors)
    ax.set_yticks(range(len(lbls))); ax.set_yticklabels(lbls, fontsize=8)
    ax.axvline(0, color='gray', lw=0.8)
    ax.set_xlabel('Coefficient (positive → Scam, negative → Legit)')
    ax.set_title(f'Feature Importance — {task_name}\n(red=Scam signal, green=Legit signal)')
    plt.tight_layout()
    path = os.path.join(MODEL_DIR, f'plot_importance_{task_name.replace(" ","_").lower()}.png')
    plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")


# ─── Core training function ───────────────────────────────────────────────────

def train_and_evaluate(
    raw_train, raw_test,
    y_train, y_test,
    task_name: str,
    class_names: list,
    use_gridsearch: bool = False,
    groups_train=None,
) -> tuple:
    """
    Train hybrid (TF-IDF + security features) classifier.
    Returns (best_model, fitted_vectorizer, metrics_dict).
    """
    _sep(f'TRAINING: {task_name}')

    # ── Preprocess text (AFTER split — no leakage) ────────────────────────────
    proc_train = _apply_preprocess(raw_train)
    proc_test  = _apply_preprocess(raw_test)

    # ── TF-IDF (fit on train only) ────────────────────────────────────────────
    vec         = _build_tfidf()
    X_tr_tfidf  = vec.fit_transform(proc_train)
    X_te_tfidf  = vec.transform(proc_test)

    # ── Security features ─────────────────────────────────────────────────────
    sec_tr = _extract_sec_matrix(raw_train)
    sec_te = _extract_sec_matrix(raw_test)

    # ── Combine: [TF-IDF | security features] ────────────────────────────────
    X_tr = _combine(X_tr_tfidf, sec_tr)
    X_te = _combine(X_te_tfidf, sec_te)

    n_classes = len(np.unique(y_train))
    avg_mode  = 'binary' if n_classes == 2 else 'weighted'
    is_binary = (n_classes == 2)

    # ── Candidate models ──────────────────────────────────────────────────────
    lr_base = LogisticRegression(
        max_iter=1000, solver='lbfgs', class_weight='balanced'
    )

    # Group-aware CV splitter: falls back to an ordinary StratifiedKFold
    # (via singleton groups) when groups_train is not supplied, so this is
    # backward compatible with callers that don't pass it.
    if groups_train is not None:
        _cv = StratifiedGroupKFold(5, shuffle=True, random_state=42)
        _cv_kwargs = {'groups': groups_train}
    else:
        _cv = StratifiedKFold(5, shuffle=True, random_state=42)
        _cv_kwargs = {}

    if use_gridsearch and is_binary:
        print("\n  Running GridSearchCV … (group-aware 5-fold, template-safe)")
        param_grid = {'C': [0.01, 0.1, 0.5, 1.0, 5.0, 10.0]}
        gs = GridSearchCV(lr_base, param_grid,
                          cv=_cv, scoring='f1', n_jobs=-1, refit=True)
        gs.fit(X_tr, y_train, **_cv_kwargs)
        best_lr   = gs.best_estimator_
        print(f"  Best params: {gs.best_params_}  CV F1: {gs.best_score_:.4f}")
    else:
        best_lr = LogisticRegression(
            C=1.0, max_iter=1000, solver='lbfgs', class_weight='balanced'
        )

    candidates = {
        'Naive Bayes':         MultinomialNB(alpha=0.5),
        'Logistic Regression': best_lr,
    }

    results        = {}
    trained_models = {}

    for name, clf in candidates.items():
        # MultinomialNB requires non-negative features — use TF-IDF only
        if name == 'Naive Bayes':
            clf.fit(X_tr_tfidf, y_train)
            preds = clf.predict(X_te_tfidf)
        else:
            clf.fit(X_tr, y_train)
            preds = clf.predict(X_te)

        results[name] = {
            'Accuracy':  accuracy_score(y_test, preds),
            'Precision': precision_score(y_test, preds, average=avg_mode, zero_division=0),
            'Recall':    recall_score(y_test, preds,    average=avg_mode, zero_division=0),
            'F1-Score':  f1_score(y_test, preds,        average=avg_mode, zero_division=0),
        }
        trained_models[name] = (clf, preds)

    # ── Print comparison ──────────────────────────────────────────────────────
    cols, cw = ['Accuracy', 'Precision', 'Recall', 'F1-Score'], 16
    print(f"\n  {'Model':<26}" + ''.join(f"{c:<{cw}}" for c in cols))
    print(f"  {'-'*26}" + '-' * (cw * len(cols)))
    for name, sc in results.items():
        print(f"  {name:<26}" + ''.join(f"{sc[c]:<{cw}.4f}" for c in cols))

    # Prefer Logistic Regression on ties — it uses the full hybrid feature set.
    def _rank(name):
        return (results[name]['F1-Score'], 1 if name == 'Logistic Regression' else 0)
    best_name              = max(results, key=_rank)
    best_model, best_preds = trained_models[best_name]
    print(f"\n  Best: {best_name}  (F1={results[best_name]['F1-Score']:.4f})")

    # ── Classification report ─────────────────────────────────────────────────
    present_enc   = sorted(set(np.array(y_test).tolist()) | set(best_preds.tolist()))
    present_names = [class_names[i] for i in present_enc]
    print(f"\n  Classification Report ({best_name}):")
    print(classification_report(y_test, best_preds,
                                labels=present_enc,
                                target_names=present_names,
                                zero_division=0))

    # ── 5-Fold CV ─────────────────────────────────────────────────────────────
    # CV pipeline uses TF-IDF only (can't wrap security features in Pipeline easily)
    cv_pipe = Pipeline([
        ('tfidf', _build_tfidf()),
        ('clf',   LogisticRegression(C=1.0, max_iter=1000,
                                     solver='lbfgs', class_weight='balanced')),
    ])
    cv_score_name = 'f1' if is_binary else 'f1_macro'
    cv_scores = cross_val_score(
        cv_pipe, proc_train, y_train,
        cv=_cv, scoring=cv_score_name, n_jobs=-1, **_cv_kwargs,
    )
    print(f"\n  5-Fold CV ({cv_score_name}, group-aware/template-safe): "
          f"[{', '.join(f'{s:.4f}' for s in cv_scores)}]")
    print(f"  Mean={cv_scores.mean():.4f}  Std=±{cv_scores.std():.4f}")

    # ── Plots ─────────────────────────────────────────────────────────────────
    print("\n  Saving evaluation plots …")
    _plot_confusion(y_test, best_preds, present_names, task_name, best_name)

    if is_binary and best_name == 'Logistic Regression':
        X_te_for_prob = X_te
        y_prob = best_model.predict_proba(X_te_for_prob)[:, 1]
        _plot_roc(y_test, y_prob, task_name)
        _plot_pr(y_test, y_prob, task_name)

    _plot_learning_curve(cv_pipe, proc_train, y_train, task_name, cv=_cv, groups=groups_train)

    if best_name == 'Logistic Regression':
        _plot_feature_importance(best_model, vec, task_name)

    metrics = dict(results[best_name])
    metrics['CV_Mean'] = float(cv_scores.mean())
    metrics['CV_Std']  = float(cv_scores.std())
    return best_model, vec, metrics


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("\n  Loading dataset …")
    df = pd.read_csv(DATA_PATH)
    print(f"  {len(df)} records")

    df['message']    = df['message'].fillna('')
    df['language']   = df['language'].fillna('English')
    df['label']      = df['label'].fillna('Legit')
    df['scam_type']  = df['scam_type'].fillna('None')
    df['risk_level'] = df['risk_level'].fillna('Low')
    df = _ensure_template_id(df)
    n_groups = df['template_id'].nunique()
    print(f"\n  Rows: {len(df)}   Unique template groups: {n_groups}"
          f"  (group-aware split prevents synthetic near-duplicates from "
          f"leaking between train/test)")

    _sep('DATASET OVERVIEW')
    print(f"\n  Labels:\n{df['label'].value_counts().to_string()}")
    print(f"\n  Languages:\n{df['language'].value_counts().to_string()}")
    print(f"\n  Scam types:\n{df['scam_type'].value_counts().to_string()}")
    print(f"\n  Risk levels:\n{df['risk_level'].value_counts().to_string()}")

    # ── Label encoders ────────────────────────────────────────────────────────
    le_label = LabelEncoder().fit(df['label'])
    le_risk  = LabelEncoder().fit(df['risk_level'])

    scam_df      = df[df['label'] == 'Scam'].copy().reset_index(drop=True)
    le_scam_type = LabelEncoder().fit(scam_df['scam_type'])

    df['label_enc']          = le_label.transform(df['label'])
    df['risk_enc']           = le_risk.transform(df['risk_level'])
    scam_df['scam_type_enc'] = le_scam_type.transform(scam_df['scam_type'])

    print(f"\n  Scam class index : {list(le_label.classes_)}")
    print(f"  Scam type classes: {list(le_scam_type.classes_)}")

    # ── Splits on RAW text (no leakage) ──────────────────────────────────────
    # group_train_test_split keeps every rendering of a given template_id
    # entirely within train OR test — see the module docstring above
    # _ensure_template_id / group_train_test_split for why this matters once
    # the dataset includes slot-filled synthetic rows.
    Xa_tr, Xa_te, ya_tr, ya_te, groups_a_tr = group_train_test_split(
        df['message'], df['label_enc'], df['template_id'], test_size=0.2, seed=42)

    scam_df = _ensure_template_id(scam_df)
    Xb_tr, Xb_te, yb_tr, yb_te, groups_b_tr = group_train_test_split(
        scam_df['message'], scam_df['scam_type_enc'], scam_df['template_id'],
        test_size=0.2, seed=42)

    Xc_tr, Xc_te, yc_tr, yc_te, groups_c_tr = group_train_test_split(
        df['message'], df['risk_enc'], df['template_id'], test_size=0.2, seed=42)

    # ── Train ─────────────────────────────────────────────────────────────────
    model_label,     vec_label,     ma = train_and_evaluate(
        Xa_tr, Xa_te, ya_tr, ya_te,
        'Scam Detection', list(le_label.classes_), use_gridsearch=True,
        groups_train=groups_a_tr)

    model_scam_type, vec_scam_type, mb = train_and_evaluate(
        Xb_tr, Xb_te, yb_tr, yb_te,
        'Scam Type Classification', list(le_scam_type.classes_),
        groups_train=groups_b_tr)

    model_risk,      vec_risk,      mc = train_and_evaluate(
        Xc_tr, Xc_te, yc_tr, yc_te,
        'Risk Level Prediction', list(le_risk.classes_),
        groups_train=groups_c_tr)

    # ── Save ──────────────────────────────────────────────────────────────────
    print("\n\n  Saving artifacts …")
    artifacts = {
        'model.pkl':           model_label,
        'vectorizer.pkl':      vec_label,
        'scam_type_model.pkl': model_scam_type,
        'scam_type_vec.pkl':   vec_scam_type,
        'risk_model.pkl':      model_risk,
        'risk_vec.pkl':        vec_risk,
        'le_label.pkl':        le_label,
        'le_scam_type.pkl':    le_scam_type,
        'le_risk.pkl':         le_risk,
    }
    for fname, obj in artifacts.items():
        path = os.path.join(MODEL_DIR, fname)
        with open(path, 'wb') as f:
            pickle.dump(obj, f)
        print(f"   {fname}")

    _sep('TRAINING COMPLETE — Summary')
    fmt = "  {:<32} Acc={:.4f}  F1={:.4f}  CV={:.4f}±{:.4f}"
    print(fmt.format('Scam Detection',          ma['Accuracy'], ma['F1-Score'], ma['CV_Mean'], ma['CV_Std']))
    print(fmt.format('Scam Type Classification',mb['Accuracy'], mb['F1-Score'], mb['CV_Mean'], mb['CV_Std']))
    print(fmt.format('Risk Level Prediction',   mc['Accuracy'], mc['F1-Score'], mc['CV_Mean'], mc['CV_Std']))
    print(f"\n  All plots saved to: {MODEL_DIR}")
    _sep()


if __name__ == '__main__':
    main()
