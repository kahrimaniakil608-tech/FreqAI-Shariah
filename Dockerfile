FROM freqtradeorg/freqtrade:stable_freqai
RUN pip install --user --only-binary=catboost --no-cache-dir catboost==1.2.10
