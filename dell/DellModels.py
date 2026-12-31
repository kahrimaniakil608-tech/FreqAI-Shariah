"""Linux Docker volume shared by all three FreqAI trainers."""
import fcntl
import os

from freqtrade.freqai.prediction_models.LightGBMRegressor import LightGBMRegressor
from freqtrade.freqai.prediction_models.XGBoostRegressor import XGBoostRegressor
from PaperCat import PaperCat


class SerialTraining:
    def train(self, *args, **kwargs):
        # An independent fd per invocation. Closing it releases the lock, even on crash.
        fd = os.open('/training', os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            return super().train(*args, **kwargs)
        finally:
            os.close(fd)


class DellLight(SerialTraining, LightGBMRegressor):
    pass


class DellXGB(SerialTraining, XGBoostRegressor):
    pass


class DellCat(SerialTraining, PaperCat):
    pass
