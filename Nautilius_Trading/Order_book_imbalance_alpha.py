from nautilus_trader.trading.strategy import Strategy
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model import OrderBook


class OrderBookImbalanceAlpha(Strategy):
    def __init__(self, instrument_id: InstrumentId, imbalance_threshold=0.6):
        super().__init__()
        self.instrument_id = instrument_id
        self.imbalance_threshold = imbalance_threshold

    def on_start(self):
        self.log.info(f"[OBI-Alpha] Started for {self.instrument_id}")
        self.subscribe_order_books(self.instrument_id)

    def on_order_book(self, book):
        best_bid_qty = book.bids[0].quantity if book.bids else 0
        best_ask_qty = book.asks[0].quantity if book.asks else 0
        total = best_bid_qty + best_ask_qty
        if total == 0:
            return

        imbalance = (best_bid_qty - best_ask_qty) / total

        if imbalance > self.imbalance_threshold:
            self.buy_market(self.instrument_id, quantity=0.001)
            self.log.info(f"[OBI-Alpha] Strong BUY pressure imbalance={imbalance:.2f}")
        elif imbalance < -self.imbalance_threshold:
            self.sell_market(self.instrument_id, quantity=0.001)
            self.log.info(f"[OBI-Alpha] Strong SELL pressure imbalance={imbalance:.2f}")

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
