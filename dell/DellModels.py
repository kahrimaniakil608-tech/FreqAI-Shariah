"""Cross-process lock shared by all three FreqAI trainers."""
import os
if os.name == 'nt':
    import msvcrt
    import time
else:
    import fcntl

from freqtrade.freqai.prediction_models.LightGBMRegressor import LightGBMRegressor
from freqtrade.freqai.prediction_models.XGBoostRegressor import XGBoostRegressor
from PaperCat import PaperCat


class SerialTraining:
    def train(self, *args, **kwargs):
        if os.name == 'nt':
            with open(os.environ['SHARIAH_TRAIN_LOCK'], 'a+b') as f:
                f.seek(0)
                while True:
                    try:
                        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                        break
                    except OSError as exc:
                        if exc.errno not in (11, 13, 36):
                            raise
                        time.sleep(1)
                try:
                    return super().train(*args, **kwargs)
                finally:
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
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
