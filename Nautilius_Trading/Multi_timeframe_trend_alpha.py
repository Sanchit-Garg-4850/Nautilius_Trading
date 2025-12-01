from nautilus_trader.trading.strategy import Strategy
from nautilus_trader.model.identifiers import InstrumentId

class MultiTimeframeAlpha(Strategy):
    def __init__(self, instrument_id: InstrumentId):
        super().__init__()
        self.instrument_id = instrument_id
        self.fast_prices, self.slow_prices = [], []

    def on_start(self):
        self.log.info(f"[MTF-Alpha] Started for {self.instrument_id}")
        self.subscribe_quote_ticks(self.instrument_id)

    def on_quote(self, quote):
        price = quote.bid
        self.fast_prices.append(price)
        self.slow_prices.append(price)

        if len(self.fast_prices) > 5: self.fast_prices.pop(0)
        if len(self.slow_prices) > 20: self.slow_prices.pop(0)

        if len(self.slow_prices) < 20:
            return

        fast_avg = sum(self.fast_prices) / len(self.fast_prices)
        slow_avg = sum(self.slow_prices) / len(self.slow_prices)

        if fast_avg > slow_avg:
            self.buy_market(self.instrument_id, quantity=0.001)
            self.log.info(f"[MTF-Alpha] Trend UP — BUY {price}")
        elif fast_avg < slow_avg:
            self.sell_market(self.instrument_id, quantity=0.001)
            self.log.info(f"[MTF-Alpha] Trend DOWN — SELL {price}")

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
