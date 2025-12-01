from nautilus_trader.trading.strategy import Strategy
from nautilus_trader.model.identifiers import InstrumentId

class MomentumAlpha(Strategy):
    def __init__(self, instrument_id: InstrumentId, momentum_window=10, threshold=0.001):
        super().__init__()
        self.instrument_id = instrument_id
        self.momentum_window = momentum_window
        self.threshold = threshold
        self.prices = []

    def on_start(self):
        self.log.info(f"[Momentum-Alpha] Started for {self.instrument_id}")
        self.subscribe_quote_ticks(self.instrument_id)

    def on_quote(self, quote):
        price = quote.bid
        self.prices.append(price)
        if len(self.prices) > self.momentum_window:
            self.prices.pop(0)

        if len(self.prices) < self.momentum_window:
            return

        momentum = price - self.prices[0]
        if momentum > self.threshold:
            self.buy_market(self.instrument_id, quantity=0.001)
            self.log.info(f"[Momentum-Alpha] BUY breakout {momentum:.6f}")
        elif momentum < -self.threshold:
            self.sell_market(self.instrument_id, quantity=0.001)
            self.log.info(f"[Momentum-Alpha] SELL breakdown {momentum:.6f}")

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

