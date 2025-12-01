import numpy as np
import pandas as pd
from decimal import Decimal
from datetime import datetime, timedelta, timezone

from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model.enums import OrderSide,BarAggregation, PriceType
from nautilus_trader.model.data import Bar, BarType, BarSpecification
from nautilus_trader.trading.strategy import Strategy
from nautilus_trader.trading.config import StrategyConfig
from nautilus_trader.model.identifiers import Venue



class MultiAssetStrategyConfig(StrategyConfig):
    assetA: str = "BTCUSDT.BINANCE"
    assetB: str = "ETHUSDT.BINANCE"
    window: int = 10
    qty: str = "0.001"


class MultiAlphaStrategy(Strategy):
    def __init__(self, config: MultiAssetStrategyConfig):
        super().__init__(config)

        self.assetA = InstrumentId.from_str(config.assetA)
        self.assetB = InstrumentId.from_str(config.assetB)
        self.window = config.window
        self.qty = Decimal(str(config.qty))

        self.bar_buffer = pd.DataFrame(
            columns=["ts", "close", "high", "low",
                     "assetA_close", "assetB_close",
                     "bid_size", "ask_size"]
        )

        self.last_ts = None
        self.alpha_states = {}

        self.bar_type_A = BarType(
            instrument_id=self.assetA,
            bar_spec=BarSpecification(1, BarAggregation.MINUTE,PriceType.LAST)
        )

        self.bar_type_B = BarType(
            instrument_id=self.assetB,
            bar_spec=BarSpecification(1, BarAggregation.MINUTE,PriceType.LAST)
        )

    def on_start(self):
        self.log.info(f"🚀 Started MultiAlphaStrategy for {self.assetA} & {self.assetB}")

        now = datetime.now(timezone.utc)
        start_time = now - timedelta(hours=1)

        try:
            self.request_bars_latest(self.bar_type_A, limit=self.window, callback=self.on_bar)
            self.request_bars_latest(self.bar_type_B, limit=self.window, callback=self.on_bar)
            self.log.info("✅ Historical bar requests sent successfully.")
        except Exception as e:
            self.log.error(f"⚠️ Failed to request bars: {e}")

            self.subscribe_bars(self.bar_type_A)
            self.subscribe_bars(self.bar_type_B)

            self.log.info("✅ Requested and subscribed for both assets.")


    def on_bar(self, bar: Bar):
        self.log.info(f"~")

        self._update_bar_data(bar, ...)
        if bar.bar_type.instrument_id == self.assetA:
            self._update_bar_data(bar, "assetA_close")
        elif bar.bar_type.instrument_id == self.assetB:
            self._update_bar_data(bar, "assetB_close")
        else:
            return

        if len(self.bar_buffer) < self.window:
            return

        self.log.info(f"~ {len(self.bar_buffer)}")

        signals = self._generate_all_signals()
        if not signals:
            return

        total_signal = np.mean(list(signals.values()))
        self.log.info(f"Signal={total_signal:.2f}, Alphas={signals}")
        if total_signal > 0.1:
            self.buy_market()
        elif total_signal < -0.1:
            self.sell_market
        
        self.alpha_states = signals
        self.log.info(f"{bar.instrument_id} close={bar.close:.2f}")

    def _update_bar_data(self, bar: Bar, field_name: str):
        self.log.info(f"updating bar data {bar.bar_type.instrument_id}")
        ts = bar.ts_event
        row = {"ts": ts, field_name: float(bar.close),
               "high": float(bar.high), "low": float(bar.low)}

        if self.last_ts == ts and not self.bar_buffer.empty:
            for key, value in row.items():
                self.bar_buffer.loc[self.bar_buffer.index[-1], key] = value

        else:
            self.last_ts = ts
            new_row = pd.DataFrame([row], columns=self.bar_buffer.columns)
            self.bar_buffer = pd.concat([self.bar_buffer, new_row], ignore_index=True).tail(500)

    def _generate_all_signals(self):
        df = self.bar_buffer.ffill().infer_objects(copy=False).dropna()
        if len(df) < self.window:
            return {}

        return {
            "alpha_1_pairs": self._alpha_pairs(df),
            "alpha_2_breakout": self._alpha_breakout(df),
            "alpha_3_mtf": self._alpha_mtf(df),
            "alpha_4_multi_asset": self._alpha_multi_asset(df),
            "alpha_5_orderbook": self._alpha_orderbook(df),
        }

    def _alpha_pairs(self, df):
        spread = np.log(df["assetA_close"]) - np.log(df["assetB_close"])
        z = (spread - spread.rolling(50).mean()) / spread.rolling(50).std()
        return float(np.tanh(z.iloc[-1]))

    def _alpha_breakout(self, df):
        high = df["high"].rolling(20).max().iloc[-1]
        low = df["low"].rolling(20).min().iloc[-1]
        close = df.get("close", df["assetA_close"]).iloc[-1]
        if close > high:
            return 1.0
        elif close < low:
            return -1.0
        return 0.0

    def _alpha_mtf(self, df):
        ema_fast = df["assetA_close"].ewm(span=10).mean().iloc[-1]
        ema_slow = df["assetA_close"].ewm(span=50).mean().iloc[-1]
        return float(np.sign(ema_fast - ema_slow))

    def _alpha_multi_asset(self, df):
        retA = df["assetA_close"].pct_change(5).iloc[-1]
        retB = df["assetB_close"].pct_change(5).iloc[-1]
        return float(np.sign(retA - retB))

    def _alpha_orderbook(self, df):
        bid = df.get("bid_size", [0])[-1]
        ask = df.get("ask_size", [0])[-1]
        imbalance = (bid - ask) / (bid + ask + 1e-9)
        if imbalance > 0.2:
            return 1.0
        elif imbalance < -0.2:
            return -1.0
        return 0.0

    def buy_market(self):
        instrument = self.cache.instrument(self.assetA)
        qty = instrument.make_qty(self.qty)
        order = self.order_factory.market(
            instrument_id=self.assetA,
            order_side=OrderSide.BUY,
            quantity=qty,
        )
        self.submit_order(order)
        self.log.info(f"📤 Submitted market BUY order for {qty} {self.assetA}")

    def sell_market(self):
        instrument = self.cache.instrument(self.assetA)
        qty = instrument.make_qty(self.qty)
        order = self.order_factory.market(
            instrument_id=self.assetA,
            order_side=OrderSide.SELL,
            quantity=qty,
        )
        self.submit_order(order)
        self.log.info(f"📤 Submitted market SELL order for {qty} {self.assetA}")

    def metrics(self):
        return {
            "alphas": self.alpha_states,
            "active_position": str(self.portfolio.position(self.assetA))
        }

    def on_connected(self):
        self.log.info("✅ Connected to Binance Testnet!")

    def on_disconnected(self):
        self.log.warning("⚠️ Disconnected from Binance Testnet.")
