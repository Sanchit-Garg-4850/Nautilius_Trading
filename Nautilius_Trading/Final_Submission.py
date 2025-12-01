import os
import logging
from decimal import Decimal
from datetime import datetime

from nautilus_trader.adapters.binance import BINANCE
from nautilus_trader.adapters.binance import (
    BinanceAccountType,
    BinanceDataClientConfig,
    BinanceExecClientConfig,
    BinanceLiveDataClientFactory,
    BinanceLiveExecClientFactory,
)
from nautilus_trader.config import (
    InstrumentProviderConfig,
    LiveExecEngineConfig,
    LoggingConfig,
    TradingNodeConfig,
)
from nautilus_trader.live.node import TradingNode
from nautilus_trader.trading.strategy import StrategyConfig
from nautilus_trader.model.identifiers import InstrumentId, TraderId,StrategyId

from Moving_average_alpha import MovingAverageAlpha
from Momentum_breakout_alpha import MomentumAlpha
from Multi_timeframe_trend_alpha import MultiTimeframeAlpha
from Cross_asset_relative_timeframe_alpha import RelativeValueAlpha
from Order_book_imbalance_alpha import OrderBookImbalanceAlpha
from Always_bus_alpha import AlwaysBuyAlpha
from combined_alpha import MultiAlphaStrategy,MultiAssetStrategyConfig

api_key = os.getenv("BINANCE_API_KEY")
secret_key = os.getenv("BINANCE_API_SECRET")

if not api_key or not secret_key:
    raise EnvironmentError("❌ Binance API key/secret not found. Set them via environment variables.")

symbol = "ETHUSDT"
instrument_id = InstrumentId.from_str(f"{symbol}.{BINANCE}")
symbol_2 = "BTCUSDT"
instrument_id_2 = InstrumentId.from_str(f"{symbol_2}.{BINANCE}")
order_qty = Decimal("0.01")

logger = logging.getLogger("nautilus")
logger.setLevel(logging.INFO)
handler = logging.FileHandler("logs/trades_summary.log")
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)

instrument_provider = InstrumentProviderConfig(load_all=True, log_warnings=False)

log_name = f"trading_node_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging_cfg=LoggingConfig(
            log_level="INFO",
            log_directory="logs",
            log_file_name=log_name
        )

exec_engine_cfg = LiveExecEngineConfig(
    reconciliation=True,
    reconciliation_lookback_mins=1440,
)

node_config = TradingNodeConfig(
    trader_id=TraderId("MULTIALPHA-001"),
    logging=logging_cfg,
    exec_engine=exec_engine_cfg,
    data_clients={
        BINANCE: BinanceDataClientConfig(
            api_key=api_key,
            api_secret=secret_key,
            account_type=BinanceAccountType.SPOT,
            testnet=True,
            instrument_provider=instrument_provider,
        ),
    },
    exec_clients={
        BINANCE: BinanceExecClientConfig(
            api_key=api_key,
            api_secret=secret_key,
            account_type=BinanceAccountType.SPOT,
            testnet=True,
            instrument_provider=instrument_provider,
        ),
    },
)
node = TradingNode(config=node_config)

config = MultiAssetStrategyConfig(
    assetA="BTCUSDT.BINANCE",
    assetB="ETHUSDT.BINANCE",
    window=5,
    qty="0.001",
)


alphas = [
    MovingAverageAlpha(instrument_id),
    MomentumAlpha(instrument_id),
    RelativeValueAlpha(instrument_a=instrument_id,instrument_b=instrument_id_2),
    MultiTimeframeAlpha(instrument_id),
    # OrderBookImbalanceAlpha(instrument_id)
    # AlwaysBuyAlpha(instrument_id),
    MultiAlphaStrategy(config)
]

for alpha in alphas:
    node.trader.add_strategy(alpha)

node.add_data_client_factory(BINANCE, BinanceLiveDataClientFactory)
node.add_exec_client_factory(BINANCE, BinanceLiveExecClientFactory)

node.build()

node.run()
