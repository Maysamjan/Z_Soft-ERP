"""One end-to-end integration test per parent business engine."""

from __future__ import annotations

from zenith.core.database.base import money
from zenith.core.models.finance import Account
from zenith.modules.catalog import CatalogService
from zenith.modules.documents import LineInput
from zenith.modules.inventory import InventoryService
from zenith.modules.parties import PartyService


def _cash(session) -> Account:
    return session.query(Account).filter(Account.code == "CASH").one()


def test_retail_full_flow(make_installation):
    """Purchase -> stock in -> Sale -> stock out -> Payment -> report."""
    inst = make_installation("GROCERY_STORE")
    ctx = inst.context
    from zenith.engines.retail import RetailEngine

    engine = RetailEngine()
    with inst.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Rice 5kg", cost_price=200, sale_price=260)
        supplier = PartyService().create(s, ctx, name="Wholesaler", roles=["SUPPLIER"])
        customer = PartyService().create(s, ctx, name="Shopper", roles=["CUSTOMER"])
        item_id, sup_id, cust_id = item.id, supplier.id, customer.id

    with inst.uow() as s:
        engine.purchase(s, ctx, supplier_id=sup_id,
                        lines=[LineInput(item_id=item_id, quantity=50, unit_price=200)])
    with inst.uow() as s:
        sale = engine.sale(s, ctx, customer_id=cust_id,
                           lines=[LineInput(item_id=item_id, quantity=8, unit_price=260)])
        sale_id, total = sale.id, sale.grand_total
    with inst.uow() as s:
        acc = _cash(s)
        engine.receive_payment(s, ctx, account_id=acc.id, amount=total,
                               customer_id=cust_id, document_id=sale_id)
        balance = engine.payments.account_balance(s, acc.id)

    with inst.session() as s:
        assert InventoryService().stock_on_hand(s, item_id) == money(42)
    assert balance == money(2080)


def test_restaurant_full_flow(make_installation):
    """Order -> Kitchen -> Payment -> ingredient consumption."""
    inst = make_installation("RESTAURANT")
    ctx = inst.context
    from zenith.app.constants import FoodOrderStatus
    from zenith.engines.food import FoodEngine

    engine = FoodEngine()
    with inst.uow() as s:
        # Ingredient carries stock; menu item does not.
        flour = CatalogService().create_item(s, ctx, name="Flour", cost_price=10, sale_price=0)
        pizza = CatalogService().create_item(s, ctx, name="Pizza", sale_price=300, track_stock=False)
        wh = InventoryService().default_warehouse(s)
        InventoryService().adjust_stock(s, ctx, item_id=flour.id, warehouse_id=wh.id, quantity=100)
        engine.add_recipe(s, ctx, menu_item_id=pizza.id, ingredient_item_id=flour.id, quantity=3)
        flour_id, pizza_id = flour.id, pizza.id

    with inst.uow() as s:
        order = engine.create_order(s, ctx, lines=[LineInput(item_id=pizza_id, quantity=2, unit_price=300)])
        order_id, total = order.id, order.grand_total
        engine.set_status(s, ctx, order_id, FoodOrderStatus.PREPARING)
    with inst.uow() as s:
        acc = _cash(s)
        engine.pay_order(s, ctx, order_id=order_id, account_id=acc.id, amount=total)

    with inst.session() as s:
        # 2 pizzas * 3 flour = 6 consumed from 100.
        assert InventoryService().stock_on_hand(s, flour_id) == money(94)


def test_repair_full_flow(make_installation):
    """Intake -> diagnosis -> repair -> parts consumption -> payment -> delivery."""
    inst = make_installation("MOBILE_REPAIR")
    ctx = inst.context
    from zenith.app.constants import RepairStatus
    from zenith.engines.repair import RepairEngine

    engine = RepairEngine()
    with inst.uow() as s:
        labor = CatalogService().create_item(s, ctx, name="Labor", is_service=True, sale_price=0)
        screen = CatalogService().create_item(s, ctx, name="Screen", cost_price=500, sale_price=800)
        wh = InventoryService().default_warehouse(s)
        InventoryService().adjust_stock(s, ctx, item_id=screen.id, warehouse_id=wh.id, quantity=5)
        customer = PartyService().create(s, ctx, name="Owner", roles=["CUSTOMER"])
        labor_id, screen_id, cust_id = labor.id, screen.id, customer.id

    with inst.uow() as s:
        repair = engine.intake(
            s, ctx, customer_id=cust_id, device="iPhone 11", fault="Broken screen",
            labor_item_id=labor_id, labor_cost=300,
            parts=[LineInput(item_id=screen_id, quantity=1, unit_price=800)],
        )
        repair_id = repair.id
        engine.set_status(s, ctx, repair_id, RepairStatus.DIAGNOSING)
        engine.set_status(s, ctx, repair_id, RepairStatus.IN_REPAIR)
    with inst.uow() as s:
        engine.complete(s, ctx, repair_id)  # posts part stock out
    with inst.uow() as s:
        acc = _cash(s)
        engine.receive_payment(s, ctx, repair_id=repair_id, account_id=acc.id,
                               amount=1100, customer_id=cust_id)
        engine.deliver(s, ctx, repair_id)

    with inst.session() as s:
        from zenith.core.models.documents import Document

        assert InventoryService().stock_on_hand(s, screen_id) == money(4)
        repair_doc = s.get(Document, repair_id)
        assert RepairEngine.status_of(repair_doc) == RepairStatus.DELIVERED.value


def test_education_full_flow(make_installation):
    """Registration -> enrollment -> attendance -> fee payment -> exam -> result."""
    inst = make_installation("SCHOOL")
    ctx = inst.context
    from zenith.engines.education import EducationEngine

    engine = EducationEngine()
    with inst.uow() as s:
        year = engine.create_year(s, ctx, "1404")
        teacher = engine.register_teacher(s, ctx, "Ustad Karim")
        klass = engine.create_class(s, ctx, name="Grade 1-A", year_id=year.id,
                                    teacher_id=teacher.id, fee_amount=5000)
        student = engine.register_student(s, ctx, "Zahra")
        student_id, class_id = student.id, klass.id

    with inst.uow() as s:
        enrollment = engine.enroll(s, ctx, student_id=student_id, class_id=class_id)
        engine.mark_attendance(s, ctx, enrollment_id=enrollment.id, status="present")
        fee = engine.charge_fee(s, ctx, student_id=student_id, amount=5000)
        fee_id = fee.id
    with inst.uow() as s:
        acc = _cash(s)
        engine.pay_fee(s, ctx, student_id=student_id, account_id=acc.id,
                       amount=5000, fee_document_id=fee_id)
    with inst.uow() as s:
        exam = engine.create_exam(s, ctx, class_id=class_id, name="Midterm", max_marks=100)
        engine.record_result(s, ctx, exam_id=exam.id, student_id=student_id, marks=88)

    with inst.session() as s:
        assert engine.outstanding_fee(s, student_id) == money(0)
        from zenith.modules.education.models import AttendanceRecord, ExamResult

        assert s.query(AttendanceRecord).count() == 1
        result = s.query(ExamResult).one()
        assert result.marks == money(88)
