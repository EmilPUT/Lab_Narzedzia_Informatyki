import pytest

from src.manager import Manager
from src.models import Parameters, ApartmentSettlement
from src.models import Bill


def test_apartment_costs_with_optional_parameters():
    manager = Manager(Parameters())
    manager.bills.append(Bill(
        apartment='apart-polanka',
        date_due='2025-03-15',
        settlement_year=2025,
        settlement_month=2,
        amount_pln=1250.0,
        type='rent'
    ))

    manager.bills.append(Bill(
        apartment='apart-polanka',
        date_due='2024-03-15',
        settlement_year=2024,
        settlement_month=2,
        amount_pln=1150.0,
        type='rent'
    ))

    manager.bills.append(Bill(
        apartment='apart-polanka',
        date_due='2024-02-02',
        settlement_year=2024,
        settlement_month=1,
        amount_pln=222.0,
        type='electricity'
    ))

    costs = manager.get_apartment_costs('apartment-1', 2024, 1)
    assert costs is None

    costs = manager.get_apartment_costs('apart-polanka', 2024, 3)
    assert costs == 0.0

    costs = manager.get_apartment_costs('apart-polanka', 2024, 1)
    assert costs == 222.0

    costs = manager.get_apartment_costs('apart-polanka', 2025, 1)
    assert costs == 910.0
    
    costs = manager.get_apartment_costs('apart-polanka', 2024)
    assert costs == 1372.0

    costs = manager.get_apartment_costs('apart-polanka')
    assert costs == 3532.0


def test_apartment_costs_for_specific_month():
    manager = Manager(Parameters())
    manager.bills = [
        Bill(apartment='apart-polanka', date_due='2024-04-10', settlement_year=2024,
             settlement_month=3, amount_pln=300.0, type='rent'),
        Bill(apartment='apart-polanka', date_due='2024-04-12', settlement_year=2024,
             settlement_month=3, amount_pln=150.0, type='electricity'),
        Bill(apartment='apart-polanka', date_due='2024-05-10', settlement_year=2024,
             settlement_month=4, amount_pln=999.0, type='rent'),
    ]

    assert manager.get_apartment_costs('missing', 2024, 3) is None
    assert manager.get_apartment_costs('apart-polanka', 2024, 2) == 0.0
    assert manager.get_apartment_costs('apart-polanka', 2024, 3) == 450.0

    with pytest.raises(ValueError):
        manager.get_apartment_costs('apart-polanka', 2024, 0)
    with pytest.raises(ValueError):
        manager.get_apartment_costs('apart-polanka', 2024, 13)


def test_apartment_settlement_balance():
    manager = Manager(Parameters())

    settlement = manager.get_settlement('apart-polanka', 2025, 1)
    assert isinstance(settlement, ApartmentSettlement)
    assert settlement.key == 'apart-polanka-2025-1'
    assert settlement.apartment == 'apart-polanka'
    assert (settlement.year, settlement.month) == (2025, 1)
    assert settlement.total_due_pln == 910.0
    assert settlement.total_transfers_pln == 0.0
    assert settlement.balance_pln == -910.0

    settlement = manager.get_settlement('apart-polanka', 2025, 2)
    assert settlement.total_due_pln == 0.0
    assert settlement.total_transfers_pln == 0.0
    assert settlement.balance_pln == 0.0

    assert manager.get_settlement('apartment-1', 2025, 1) is None
    with pytest.raises(ValueError):
        manager.get_settlement('apart-polanka', 2025, 13)


def test_tenants_settlements_share_and_balance():
    manager = Manager(Parameters())
    apartment_settlement = manager.get_settlement('apart-polanka', 2025, 1)

    settlements = manager.create_tenants_settlements(apartment_settlement)
    assert len(settlements) == 3
    for s in settlements:
        assert s.apartment_settlement == apartment_settlement.key
        assert s.total_due_pln == pytest.approx(910.0 / 3)
        assert s.balance_pln == pytest.approx(-910.0 / 3)
    assert sum(s.total_due_pln for s in settlements) == pytest.approx(910.0)

    del manager.tenants['tenant-3']
    settlements = manager.create_tenants_settlements(apartment_settlement)
    assert len(settlements) == 2
    assert settlements[0].total_due_pln == 455.0
    assert settlements[0].balance_pln == -455.0

    del manager.tenants['tenant-2']
    settlements = manager.create_tenants_settlements(apartment_settlement)
    assert len(settlements) == 1
    assert settlements[0].total_due_pln == 910.0
    assert settlements[0].balance_pln == -910.0

    del manager.tenants['tenant-1']
    assert manager.create_tenants_settlements(apartment_settlement) == []
