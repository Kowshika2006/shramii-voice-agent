"""Mock data: 10 visits tomorrow, 3 technicians, 4 people waiting."""

TECHNICIANS = [
    {"id": "T1", "name": "Ravi Kumar", "skills": ["fridge", "ac"], "area": "North"},
    {"id": "T2", "name": "Suresh Yadav", "skills": ["washing_machine", "geyser"], "area": "South"},
    {"id": "T3", "name": "Amit Singh", "skills": ["tv", "microwave", "ac"], "area": "Central"},
]

SLOTS = ["09:00", "11:00", "13:00", "15:00", "17:00"]

# status starts as "pending_confirmation" - the calling agent updates it
VISITS = [
    {"id": "V1",  "customer": "Priya Sharma",  "appliance": "fridge",          "slot": "09:00", "technician": "T1", "status": "confirmed"},
    {"id": "V2",  "customer": "Rahul Verma",   "appliance": "ac",              "slot": "11:00", "technician": "T1", "status": "confirmed"},
    {"id": "V3",  "customer": "Anita Desai",   "appliance": "washing_machine", "slot": "09:00", "technician": "T2", "status": "confirmed"},
    {"id": "V4",  "customer": "Vikram Mehta",  "appliance": "geyser",          "slot": "11:00", "technician": "T2", "status": "confirmed"},
    {"id": "V5",  "customer": "Sneha Patil",   "appliance": "tv",              "slot": "09:00", "technician": "T3", "status": "confirmed"},
    {"id": "V6",  "customer": "Arjun Nair",    "appliance": "microwave",       "slot": "11:00", "technician": "T3", "status": "confirmed"},
    {"id": "V7",  "customer": "Kavita Rao",    "appliance": "ac",              "slot": "13:00", "technician": "T3", "status": "pending_confirmation"},
    {"id": "V8",  "customer": "Mohd Faizan",   "appliance": "fridge",          "slot": "13:00", "technician": "T1", "status": "pending_confirmation"},
    {"id": "V9",  "customer": "Divya Iyer",    "appliance": "washing_machine", "slot": "13:00", "technician": "T2", "status": "pending_confirmation"},
    {"id": "V10", "customer": "Rohan Gupta",   "appliance": "tv",              "slot": "15:00", "technician": "T3", "status": "pending_confirmation"},
]

WAITING_LIST = [
    {"id": "W1", "customer": "Meera Joshi",   "appliance": "fridge",          "preferred_slot": "13:00"},
    {"id": "W2", "customer": "Karan Malhotra","appliance": "washing_machine", "preferred_slot": "13:00"},
    {"id": "W3", "customer": "Pooja Singh",   "appliance": "ac",              "preferred_slot": "15:00"},
    {"id": "W4", "customer": "Nikhil Bose",   "appliance": "microwave",       "preferred_slot": "11:00"},
]
