from ScreenedSpot import ScreenedSpot

class Trend(ScreenedSpot):
    startup_candle_count = 240

    def populate_indicators(self, dataframe, metadata):
        price = dataframe.close
        dataframe["hold_spot"] = price.ewm(span=20).mean() > price.ewm(span=80).mean()
        return dataframe

    def populate_entry_trend(self, dataframe, metadata):
        dataframe["enter_long"] = (dataframe.hold_spot & (dataframe.volume > 0)).astype(int)
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        dataframe["exit_long"] = (~dataframe.hold_spot).astype(int)
        return dataframe

class QLearning(Trend):
    """Walk forward with two possible holdings, EUR or spot. No short actions."""
    def populate_indicators(self, dataframe, metadata):
        from collections import defaultdict
        q = defaultdict(float)
        momentum = dataframe.close.pct_change(5).fillna(0)
        states = ((momentum > .002).astype(int) - (momentum < -.002).astype(int)).tolist()
        returns = dataframe.close.pct_change().fillna(0).tolist()
        position = 0
        history = []
        for i, state in enumerate(states):
            if i:
                previous = states[i-1]
                targets = {}
                for held in (0, 1):
                    for action in (0, 1):
                        reward = action * returns[i] - .001 * abs(action-held)
                        future = max(q[state,action,0], q[state,action,1])
                        targets[previous,held,action] = reward + .9 * future
                for key, target in targets.items():
                    q[key] += .1 * (target - q[key])
            position = int(i >= 200 and q[state,position,1] > q[state,position,0])
            history.append(bool(position))
        dataframe["hold_spot"] = history
        return dataframe
