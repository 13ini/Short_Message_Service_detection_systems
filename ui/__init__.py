"""
ui package
==========
Presentation-layer code for the SMS Scam Detector dashboard.

Nothing in this package touches the trained models, the feature-extraction
pipeline, or the prediction logic in `utils/` or `model/`. It only renders,
scores-for-display, and packages the outputs those modules already produce.
Keeping this boundary strict means the ML pipeline can be graded/audited
independently of the UI.
"""
