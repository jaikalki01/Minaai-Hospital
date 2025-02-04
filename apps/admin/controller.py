# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""


from apps.admin.forms import *
from apps.common.models import *
from apps import db
from datetime import datetime, date
from sqlalchemy import func, and_
from sqlalchemy import or_
# Inspiration -> https://www.vitoshacademy.com/hashing-passwords-in-python/

"""def total_balance():
    total_credit = db.session.query(db.func.sum(Expense.amount)).filter_by(trans_type='Credit').scalar() or 0
    total_debit = db.session.query(db.func.sum(Expense.amount)).filter_by(trans_type='Debit').scalar() or 0
    return total_credit - total_debit"""





def get_total_enquiry():
    """Fetch total users based on access level."""
    return CallbackRequest.query.count()

def get_total_users_by_access(access_level):
    """Fetch total users based on access level."""
    return Users.query.filter_by(access=access_level).count()



def get_users_list_by_access(access_level, limit=7):
    """Fetch a list of users based on access level."""
    return Users.query.filter_by(access=access_level).order_by(Users.id.desc()).limit(limit).all()
