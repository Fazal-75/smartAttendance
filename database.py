import csv
import os

STUDENTS_FILE = "students.csv"
TEACHERS_FILE = "teachers.csv"
ATTENDANCE_FILE = "attendance.csv"

def init_db():
    if not os.path.exists(STUDENTS_FILE):
        with open(STUDENTS_FILE, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["internal_id", "roll_no", "name"])
            
    if not os.path.exists(TEACHERS_FILE):
        with open(TEACHERS_FILE, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["id", "name", "subject"])
            
    if not os.path.exists(ATTENDANCE_FILE):
        with open(ATTENDANCE_FILE, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["id", "roll_no", "name", "subject", "date", "time", "day", "teacher"])

def save_student(roll_no, name):
    internal_id = 1
    
    # Check if student already exists and calculate next ID
    if os.path.exists(STUDENTS_FILE):
        with open(STUDENTS_FILE, mode='r', newline='') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            for row in rows:
                if row["roll_no"] == roll_no:
                    return int(row["internal_id"])
            if rows:
                internal_id = int(rows[-1]["internal_id"]) + 1
                
    with open(STUDENTS_FILE, mode='a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([internal_id, roll_no, name])
        
    return internal_id

def get_student_by_id(internal_id):
    if not os.path.exists(STUDENTS_FILE): return None
    with open(STUDENTS_FILE, mode='r', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if int(row["internal_id"]) == internal_id:
                return {'roll_no': row["roll_no"], 'name': row["name"]}
    return None

def save_teacher(name, subject):
    teacher_id = 1
    if os.path.exists(TEACHERS_FILE):
        with open(TEACHERS_FILE, mode='r', newline='') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            if rows:
                teacher_id = int(rows[-1]["id"]) + 1
                
    with open(TEACHERS_FILE, mode='a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([teacher_id, name, subject])

def get_all_teachers():
    if not os.path.exists(TEACHERS_FILE): return []
    with open(TEACHERS_FILE, mode='r', newline='') as f:
        reader = csv.DictReader(f)
        return [{'id': int(row["id"]), 'name': row["name"], 'subject': row["subject"]} for row in reader]

def mark_attendance(roll_no, name, subject, date, time_str, day, teacher):
    att_id = 1
    if os.path.exists(ATTENDANCE_FILE):
        with open(ATTENDANCE_FILE, mode='r', newline='') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            # Check for duplicates on the same date for the same subject
            for row in rows:
                if row["roll_no"] == roll_no and row["subject"] == subject and row["date"] == date:
                    return False # Already marked today
            if rows:
                att_id = int(rows[-1]["id"]) + 1
                
    with open(ATTENDANCE_FILE, mode='a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([att_id, roll_no, name, subject, date, time_str, day, teacher])
    
    return True
