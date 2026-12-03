"""eq #51: a paper book rebalances only when its latest allocations differ from the ones it last traded to."""
import pandas as pd

from eqdesk.brokers.paper_book import PaperBook


def weights(**w):
    return pd.DataFrame({"ticker": list(w), "weight": list(w.values())})


def test_a_new_quarters_weights_need_a_rebalance():
    assert PaperBook.needs_rebalance(weights(A=0.5, C=0.5), weights(A=0.5, B=0.5))


def test_the_same_weights_in_another_order_do_not():
    assert not PaperBook.needs_rebalance(weights(B=0.5, A=0.5), weights(A=0.5, B=0.5))


def test_float_noise_does_not():
    assert not PaperBook.needs_rebalance(weights(A=0.5 + 1e-12, B=0.5), weights(A=0.5, B=0.5))


def test_no_allocations_means_nothing_to_trade():
    assert not PaperBook.needs_rebalance(pd.DataFrame(), weights(A=1.0))


def test_no_traded_allocations_on_record_means_a_rebalance():
    assert PaperBook.needs_rebalance(weights(A=1.0), pd.DataFrame())
