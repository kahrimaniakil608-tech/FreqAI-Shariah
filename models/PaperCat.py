import os
from freqtrade.freqai.base_models.BaseRegressionModel import BaseRegressionModel

class PaperCat(BaseRegressionModel):
    def fit(self, data_dictionary, dk, **kwargs):
        from catboost import CatBoostRegressor
        d = data_dictionary
        model = CatBoostRegressor(iterations=180, depth=5, thread_count=1 if "DELL_PAIRS" in os.environ else 2,
                                  verbose=False, allow_writing_files=False)
        model.fit(d["train_features"], d["train_labels"].values.ravel(),
                  sample_weight=d["train_weights"])
        return model
