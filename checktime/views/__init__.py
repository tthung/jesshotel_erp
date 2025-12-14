# from .checktime import CheckTime
from checktime.views.checktime import checkin_view, checkout_view
from checktime.views.working_hours import working_hours, get_user_events, add_checktime
from checktime.views.employee_working_day import employees_working_today
from checktime.views.salary_calculation import salary_calculation_view, update_salary
from checktime.views.pending_approve import pending_approve, action_approve

__all__ = [
    checkin_view,
    checkout_view,
    working_hours,
    get_user_events, 
    add_checktime,
    employees_working_today,
    salary_calculation_view,
    update_salary,
    pending_approve,
    action_approve,
]