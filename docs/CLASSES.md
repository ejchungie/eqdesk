# Classes in eqdesk

Made by `class_diagrams.py` from the code (do not edit by hand; run it again after code changes).
One diagram per package. `A <|-- B`: B inherits from A. `A --> B`: A holds or is given a B.
Methods shown are the public ones (and `__init__`); private helpers are left out.

## src/eqdesk/book

`Book` (book.py)

```mermaid
classDiagram
    class Book {
        +__init__()
        +constituents()
        +tickers()
        +ticker_factors()
        +prices_and_normalized()
        +check_year_gaps()
        +results()
        +latest_allocations()
        +9 more methods()
    }
    Book --> AFactorStrategy
    Book --> BookProvider
    Book --> FactorProvider
    Book --> FinancialProvider
    Book --> PriceProvider
```

## src/eqdesk/brokers

`BaseBroker` (base_broker.py), `BookLedger` (book_ledger.py), `Paper` (paper.py), `PaperBook` (paper_book.py), `PaperReader` (paper_reader.py)

```mermaid
classDiagram
    class BaseBroker {
        +region()
        +broker()
        +buy()
        +sell()
        +positions()
        +account()
        +history()
        +fills()
    }
    class BookLedger {
        +__init__()
        +open()
        +next_order_id()
        +record()
        +shares()
        +mark()
        +positions_value()
        +positions()
        +4 more methods()
    }
    class Paper {
        +__init__()
        +region()
        +broker()
        +set_prices()
        +buy()
        +sell()
        +positions()
        +account()
        +2 more methods()
    }
    class PaperBook {
        +__init__()
        +held()
        +last_trade_date()
        +needs_rebalance()
        +first_buy()
        +rebalance()
        +revalue()
        +save()
        +1 more methods()
    }
    class PaperReader {
        +__init__()
        +account()
        +value()
        +positions()
        +trades()
        +holdings_history()
        +performers()
        +summary()
    }
    BaseBroker <|-- Paper
    Paper --> BookLedger
    Paper --> Regions
    PaperBook --> BookLedger
    PaperBook --> Paper
```

## src/eqdesk/checks

`Status` (result.py), `CheckResult` (result.py), `CheckSettings` (settings.py), `PaperData` (trades.py), `YearGapError` (year_gaps.py)

```mermaid
classDiagram
    class Status {
    }
    class CheckResult {
        name
        status
        message
        rows
        note
        +judge()
        +accept()
        +to_document()
        +line()
    }
    class CheckSettings {
        daily_move_limit
        limit_is_hard
        stale_days
        statement_jump
        has_filing_dates
        dividends
        +1 more fields
    }
    class PaperData {
        account
        trades
        positions
        value
        holdings_history
    }
    class YearGapError {
        +__init__()
    }
    CheckResult --> Status
```

## src/eqdesk/data_definitions

`Regions` (regions.py), `UniverseType` (universe.py), `Universe` (universe.py)

```mermaid
classDiagram
    class Regions {
        +__init__()
    }
    class UniverseType {
    }
    class Universe {
        region
        index_size
        universe_type
        holdings
        +name()
        +number_of_holdings()
    }
    Universe --> Regions
    Universe --> UniverseType
```

## src/eqdesk/database

`MongoDb` (mongodb.py)

```mermaid
classDiagram
    class MongoDb {
        +__init__()
        +connect()
        +insert_one()
        +insert_many()
        +upsert_by_field()
        +find_unique_values()
        +find_one()
        +find_many()
        +6 more methods()
    }
```

## src/eqdesk/pipeline

`PriceUpdater` (price_updater.py)

```mermaid
classDiagram
    class PriceUpdater {
        +__init__()
        +update()
        +latest()
        +latest_benchmark()
    }
```

## src/eqdesk/providers

`BaseProvider` (base_provider.py), `BookProvider` (book_provider.py), `FactorProvider` (factor_provider.py), `FinancialProvider` (financial_provider.py), `PriceProvider` (price_provider.py)

```mermaid
classDiagram
    class BaseProvider {
        +__init__()
    }
    class BookProvider {
        +__init__()
    }
    class FactorProvider {
        +__init__()
    }
    class FinancialProvider {
        +__init__()
    }
    class PriceProvider {
        +__init__()
    }
    BaseProvider --> MongoDb
    BaseProvider <|-- BookProvider
    BookProvider --> AFactorStrategy
    BaseProvider <|-- FactorProvider
    FactorProvider --> Regions
    BaseProvider <|-- FinancialProvider
    FinancialProvider --> Regions
    BaseProvider <|-- PriceProvider
    PriceProvider --> Regions
```

## src/eqdesk/strategy

`AFactorStrategy` (afactorstrategy.py), `AMultiFactorStrategy` (amultifactorstrategy.py), `ASingleFactorStrategy` (asinglefactorstrategy.py)

```mermaid
classDiagram
    class AFactorStrategy {
        +__init__()
        +factors()
        +normalize_factors()
        +strategy_specific()
        +historical_performance()
        +recommendations()
    }
    class AMultiFactorStrategy {
        +__init__()
        +factors()
        +normalize_factors()
        +model_calculations()
    }
    class ASingleFactorStrategy {
        +__init__()
        +factor()
        +factors()
        +normalize_factors()
    }
    AFactorStrategy --> Universe
    AFactorStrategy <|-- AMultiFactorStrategy
    AMultiFactorStrategy --> Universe
    AFactorStrategy <|-- ASingleFactorStrategy
    ASingleFactorStrategy --> Universe
```
