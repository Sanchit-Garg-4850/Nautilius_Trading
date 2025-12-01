import time
from nautilus_trader.model.enums import OrderSide, TriggerType
from nautilus_trader.model.orders import MarketOrder
from nautilus_trader.trading.strategy import Strategy,StrategyConfig

config = StrategyConfig(
    strategy_id="ALWAYSBUY-ETH",
    order_id_tag="ALPHA",
    manage_contingent_orders=False,
    manage_gtd_expiry=False,
)

class AlwaysBuyAlpha(Strategy):
    def __init__(self, instrument_id, order_size=0.01, config=config):
        super().__init__(config=config)
        self.instrument_id = instrument_id
        self.order_size = order_size
        self.last_order_time = 0

    def on_start(self):
        self.log.info(f"🚀 AlwaysBuyAlpha started for {self.instrument_id}")
        self.subscribe_quote_ticks(self.instrument_id)

    def on_quote_tick(self, quote):
        bid = quote.bid_price
        ask = quote.ask_price
        self.log.info(f"Received tick for {self.instrument_id} | Bid={bid}, Ask={ask} → Buying!")

        now = time.time()
        if now - self.last_order_time < 10:  # prevent flooding orders
            return
        self.last_order_time = now

        try:
            self.buy_market()
        except Exception as e:
            self.log.error(f"Error submitting buy order: {e}")

    def buy_market(self):
        instrument = self.cache.instrument(self.instrument_id)
        qty = instrument.make_qty(0.002)
    
        order: MarketOrder = self.order_factory.market(
            instrument_id=self.instrument_id,
            order_side=OrderSide.BUY,
            quantity=qty,
        )
    
        self.submit_order(order)
        self.log.info(f"📤 Submitted market BUY order for {qty} {self.instrument_id}")

    def on_order_submitted(self, event):
        self.log.info(f"📨 Order submitted: {event.client_order_id}")

    def on_order_accepted(self, event):
        self.log.info(f"✅ Order accepted: {event.client_order_id}")

    def on_order_filled(self, event):
        self.log.info(f"💰 Order filled: {event.client_order_id} | Qty={event.last_qty}, Price={event.last_px}")

    def on_order_rejected(self, event):
        self.log.error(f"❌ Order rejected: {event.reason}")


