import os

SECRET_KEY = os.environ.get('JWT_SECRET', 'sgi_attendance_secret_key_2024')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 30  # 30 days

SLOT_TIMES = {
    1: ("09:00", "10:00"),
    2: ("10:00", "11:00"),
    3: ("11:15", "12:15"),
    4: ("12:15", "13:15"),
    5: ("14:00", "15:00"),
    6: ("15:00", "16:00"),
    7: ("16:15", "17:15"),
}

BRANCHES = [
    "Computer", "Mechanical", "Civil", "Electrical",
    "Electronics", "Basic Sci. & Humanities"
]
