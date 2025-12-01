import time
from nautilus_trader.trading.strategy import Strategy, StrategyConfig
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model.enums import OrderSide
from nautilus_trader.model.orders import MarketOrder

config = StrategyConfig(
    strategy_id="MOVINGAVG-ETH",
    order_id_tag="ALPHA1",
    manage_contingent_orders=False,
    manage_gtd_expiry=False,
)


class MovingAverageAlpha(Strategy):
    def __init__(self, instrument_id: InstrumentId, short_window=5, long_window=20, order_size=0.002, config=config):
        super().__init__(config=config)
        self.instrument_id = instrument_id
        self.short_window = short_window
        self.long_window = long_window
        self.order_size = order_size
        self.short_ma = []
        self.long_ma = []
        self.last_signal = None
        self.last_order_time = 0

    def on_start(self):
        self.log.info(f"🚀 [MA-Alpha] Started for {self.instrument_id}")
        self.subscribe_quote_ticks(self.instrument_id)

    def on_quote_tick(self, quote):

        price = quote.bid_price
        self.short_ma.append(price)
        self.long_ma.append(price)

        if len(self.short_ma) > self.short_window:
            self.short_ma.pop(0)
        if len(self.long_ma) > self.long_window:
            self.long_ma.pop(0)

        if len(self.long_ma) < self.long_window:
            return

        short_avg = sum(self.short_ma) / len(self.short_ma)
        long_avg = sum(self.long_ma) / len(self.long_ma)

        now = time.time()
        if now - self.last_order_time < 10:
            return

        if short_avg > long_avg and self.last_signal != "BUY":
            self.buy_market()
            self.last_signal = "BUY"
            self.last_order_time = now
            self.log.info(f"📈 [MA-Alpha] BUY @ {price}")
        elif short_avg < long_avg and self.last_signal != "SELL":
            self.sell_market()
            self.last_signal = "SELL"
            self.last_order_time = now
            self.log.info(f"📉 [MA-Alpha] SELL @ {price}")

    def buy_market(self):
        instrument = self.cache.instrument(self.instrument_id)
        qty = instrument.make_qty(self.order_size)
        order = self.order_factory.market(
            instrument_id=self.instrument_id,
            order_side=OrderSide.BUY,
            quantity=qty,
        )
        self.submit_order(order)
        self.log.info(f"📤 Submitted market BUY order for {qty} {self.instrument_id}")

    def sell_market(self):
        instrument = self.cache.instrument(self.instrument_id)
        qty = instrument.make_qty(self.order_size)
        order = self.order_factory.market(
            instrument_id=self.instrument_id,
            order_side=OrderSide.SELL,
            quantity=qty,
        )
        self.submit_order(order)
        self.log.info(f"📤 Submitted market SELL order for {qty} {self.instrument_id}")

    def on_order_submitted(self, event):
        self.log.info(f"📨 Order submitted: {event.client_order_id}")

    def on_order_accepted(self, event):
        self.log.info(f"✅ Order accepted: {event.client_order_id}")

    def on_order_filled(self, event):
        self.log.info(f"💰 Order filled: {event.client_order_id} | Qty={event.last_qty}, Price={event.last_px}")

    def on_order_rejected(self, event):
        self.log.error(f"❌ Order rejected: {event.reason}")
