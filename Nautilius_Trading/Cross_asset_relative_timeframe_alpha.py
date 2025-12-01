from nautilus_trader.trading.strategy import Strategy
from nautilus_trader.model.identifiers import InstrumentId

instrument_a = "BTCUSDT.BINANCE"
instrument_b = "ETHUSDT.BINANCE"

class RelativeValueAlpha(Strategy):
    def __init__(self, instrument_a: InstrumentId, instrument_b: InstrumentId, spread_threshold=0.002):
        super().__init__()
        self.instrument_a = instrument_a
        self.instrument_b = instrument_b
        self.spread_threshold = spread_threshold
        self.last_spread = None
        self.prices = {}

    def on_start(self):
        self.log.info(f"[RV-Alpha] Started for {self.instrument_a} vs {self.instrument_b}")
        self.subscribe_quote_ticks(self.instrument_a)
        self.subscribe_quote_ticks(self.instrument_b)

    def on_quote(self, quote):
        self.prices[quote.instrument_id] = quote.bid
        if len(self.prices) < 2:
            return

        spread = self.prices[self.instrument_a] / self.prices[self.instrument_b] - 1
        if self.last_spread is None:
            self.last_spread = spread
            return

        delta = spread - self.last_spread
        if delta > self.spread_threshold:
            self.sell_market(self.instrument_a, quantity=0.001)
            self.buy_market(self.instrument_b, quantity=0.001)
            self.log.info(f"[RV-Alpha] SELL {self.instrument_a} / BUY {self.instrument_b} Δ={delta:.5f}")
        elif delta < -self.spread_threshold:
            self.buy_market(self.instrument_a, quantity=0.001)
            self.sell_market(self.instrument_b, quantity=0.001)
            self.log.info(f"[RV-Alpha] BUY {self.instrument_a} / SELL {self.instrument_b} Δ={delta:.5f}")

        self.last_spread = spread

    def on_order_filled(self, event):
        self.log.info(f"[TRADE FILLED] {event.side.name} {event.quantity} @ {event.price}")
        self.log.info(f"Portfolio value: {self.trader.portfolio.total_value}")
    
    # def on_quote_tick(self, tick: QuoteTick):
        # self.log.info(f"Tick {tick.instrument_id} | Bid: {tick.bid_price} | Ask: {tick.ask_price}")

    def on_order_submitted(self, event):
        self.log.info(f"[ORDER SUBMITTED] {event.instrument_id}: {event.order_id}")

    def on_order_accepted(self, event):
        self.log.info(f"[ORDER ACCEPTED] {event.instrument_id}: {event.order_id}")

    def on_order_rejected(self, event):
        self.log.warning(
            f"[ORDER REJECTED] {event.instrument_id}: reason={event.text}"
        )

    def on_order_cancelled(self, event):
        self.log.info(f"[CANCELLED] {event.instrument_id}: {event.order_id}")

