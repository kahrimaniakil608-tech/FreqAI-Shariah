FROM freqtradeorg/freqtrade:stable_freqai
RUN pip install --user --no-cache-dir catboost==1.2.8
