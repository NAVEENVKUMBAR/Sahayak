import streamlit as st
import google.generativeai as genai  # type: ignore[reportPrivateImportUsage]
import pytesseract
import fitz
import json
import pandas as pd
import re
from utils import (
    extract_pdf_text,
    clean_json,
    GEMINI_PROMPT,
    MCQ_PROMPT,
    WORKSHEET_PROMPT,
    FLASHCARD_PROMPT
)
import os
from datetime import datetime

# Try to import pymongo, but make it optional
try:
    from pymongo import MongoClient
    MONGO_AVAILABLE = True
    print("pymongo imported successfully in main app")
except ImportError as e:
    MONGO_AVAILABLE = False
    print(f"pymongo import failed in main app: {e}")
    # st.warning("MongoDB support not available. Data will be stored in session state only.")

# Initialize MongoDB collections as None
client = None
db = None
users_collection = None
students_collection = None
content_collection = None
assignments_collection = None
quiz_results_collection = None
worksheet_submissions_collection = None
worksheet_evaluations_collection = None
session_state_collection = None  # Add this line

# ------------------------------------------------------
# STREAMLIT PAGE CONFIG
# ------------------------------------------------------
st.set_page_config(
    page_title="Sahayak+  - The AI That Reads Between the Lines",
    layout="wide",
    page_icon="📖",
    initial_sidebar_state="expanded"
)

# ------------------------------------------------------
# MONGODB CONFIGURATION
# ------------------------------------------------------
print(f"MONGO_AVAILABLE flag: {MONGO_AVAILABLE}")
if MONGO_AVAILABLE:
    try:
        print("Attempting to connect to MongoDB...")
        # Connect to MongoDB (using default localhost:27017)
        client = MongoClient('mongodb://localhost:27017/')
        db = client['sahayak_db']
        
        # Collections
        users_collection = db['users']
        students_collection = db['students']
        content_collection = db['generated_content']
        assignments_collection = db['assignments']
        quiz_results_collection = db['quiz_results']
        worksheet_submissions_collection = db['worksheet_submissions']
        worksheet_evaluations_collection = db['worksheet_evaluations']
        processed_textbooks_collection = db['processed_textbooks']
        teacher_profiles_collection = db['teacher_profiles']
        uploaded_pdfs_collection = db['uploaded_pdfs']  # Add this line
        session_state_collection = db['session_state']  # Add this line
        
        print("MongoDB collections initialized")
        
        # Test connection
        ping_result = client.admin.command('ping')
        print(f"MongoDB ping result: {ping_result}")
        st.success("Connected to MongoDB successfully!")
        print("MongoDB connected successfully in application")
    except Exception as e:
        st.error(f"Failed to connect to MongoDB: {e}")
        print(f"MongoDB connection failed in application: {e}")
        # Fallback to session state if MongoDB is not available
        client = None
else:
    client = None
    st.info("Running in session state mode (MongoDB not available)")
    print("MongoDB not available in application")

# ------------------------------------------------------
# GEMINI SETUP
# ------------------------------------------------------
genai.configure(api_key="AIzaSyDjjZjbAzpf9z_DVuqu773gWQ8CtifDMYA")#type: ignore[reportUnknownMemberType]
model = genai.GenerativeModel("gemini-2.5-flash") #type: ignore[reportUnknownMemberType]

# Initialize session state - only initialize if not already loaded from MongoDB
if 'user_type' not in st.session_state:
    st.session_state.user_type = None
if 'teacher_profile' not in st.session_state:
    st.session_state.teacher_profile = {}
if 'students' not in st.session_state:
    st.session_state.students = []
if 'generated_content' not in st.session_state:
    st.session_state.generated_content = []
if 'assignments' not in st.session_state:
    st.session_state.assignments = []
if 'extracted_text' not in st.session_state:
    st.session_state.extracted_text = ""
if 'processed_textbooks' not in st.session_state:
    st.session_state.processed_textbooks = []
if 'registered_users' not in st.session_state:
    st.session_state.registered_users = []
if 'uploaded_pdfs' not in st.session_state:
    st.session_state.uploaded_pdfs = []

# Load data from MongoDB if available (load regardless of session state emptiness)
if MONGO_AVAILABLE and client:
    try:
        # Load students from MongoDB
        if students_collection is not None:
            student_count = students_collection.count_documents({})
            if student_count > 0:
                loaded_students = list(students_collection.find({}, {'_id': 0}))
                # Ensure student IDs are unique and properly sequenced
                max_id = 0
                for student in loaded_students:
                    if student["id"] > max_id:
                        max_id = student["id"]
                st.session_state.students = loaded_students
                print(f"Loaded {len(st.session_state.students)} students from MongoDB")
            else:
                print("No students found in MongoDB")
        else:
            print("Students collection not available")
        
        # Load generated content from MongoDB
        if content_collection is not None:
            content_count = content_collection.count_documents({})
            if content_count > 0:
                loaded_content = list(content_collection.find({}, {'_id': 0}))
                # Ensure content IDs are unique and properly sequenced
                max_id = 0
                for item in loaded_content:
                    if item["id"] > max_id:
                        max_id = item["id"]
                st.session_state.generated_content = loaded_content
                print(f"Loaded {len(st.session_state.generated_content)} content items from MongoDB")
            else:
                print("No generated content found in MongoDB")
        else:
            print("Content collection not available")
        
        # Load assignments from MongoDB
        if assignments_collection is not None:
            assignment_count = assignments_collection.count_documents({})
            if assignment_count > 0:
                loaded_assignments = list(assignments_collection.find({}, {'_id': 0}))
                # Ensure assignment IDs are unique and properly sequenced
                max_id = 0
                for assignment in loaded_assignments:
                    if assignment["id"] > max_id:
                        max_id = assignment["id"]
                st.session_state.assignments = loaded_assignments
                print(f"Loaded {len(st.session_state.assignments)} assignments from MongoDB")
            else:
                print("No assignments found in MongoDB")
        else:
            print("Assignments collection not available")
        
        # Load registered users from MongoDB
        if users_collection is not None:
            user_count = users_collection.count_documents({})
            if user_count > 0:
                st.session_state.registered_users = list(users_collection.find({}, {'_id': 0}))
                print(f"Loaded {len(st.session_state.registered_users)} users from MongoDB")
            else:
                print("No users found in MongoDB")
        else:
            print("Users collection not available")
            
        # Load processed textbooks from MongoDB
        if processed_textbooks_collection is not None:
            textbook_count = processed_textbooks_collection.count_documents({})
            if textbook_count > 0:
                loaded_textbooks = list(processed_textbooks_collection.find({}, {'_id': 0}))
                # Ensure textbook IDs are unique and properly sequenced
                max_id = 0
                for textbook in loaded_textbooks:
                    if textbook["id"] > max_id:
                        max_id = textbook["id"]
                st.session_state.processed_textbooks = loaded_textbooks
                print(f"Loaded {len(st.session_state.processed_textbooks)} processed textbooks from MongoDB")
            else:
                print("No processed textbooks found in MongoDB")
        else:
            print("Processed textbooks collection not available")
            
        # Load teacher profiles from MongoDB
        if teacher_profiles_collection is not None:
            profile_count = teacher_profiles_collection.count_documents({})
            if profile_count > 0:
                # Load the first teacher profile (assuming one teacher per session)
                teacher_profile = teacher_profiles_collection.find_one({}, {'_id': 0})
                if teacher_profile:
                    st.session_state.teacher_profile = teacher_profile
                    print("Loaded teacher profile from MongoDB")
            else:
                print("No teacher profiles found in MongoDB")
        else:
            print("Teacher profiles collection not available")
            
        # Load uploaded PDFs from MongoDB
        if uploaded_pdfs_collection is not None:
            pdf_count = uploaded_pdfs_collection.count_documents({})
            if pdf_count > 0:
                loaded_pdfs = list(uploaded_pdfs_collection.find({}, {'_id': 0}))
                # Ensure PDF IDs are unique and properly sequenced
                max_id = 0
                for pdf in loaded_pdfs:
                    if pdf["id"] > max_id:
                        max_id = pdf["id"]
                st.session_state.uploaded_pdfs = loaded_pdfs
                print(f"Loaded {len(st.session_state.uploaded_pdfs)} uploaded PDFs from MongoDB")
            else:
                print("No uploaded PDFs found in MongoDB")
        else:
            print("Uploaded PDFs collection not available")
            
        # Load session state from MongoDB
        if session_state_collection is not None:
            session_count = session_state_collection.count_documents({})
            if session_count > 0:
                # Load the session state
                saved_session = session_state_collection.find_one({}, {'_id': 0})
                if saved_session:
                    # Restore session state values
                    if 'user_type' in saved_session:
                        st.session_state.user_type = saved_session['user_type']
                    if 'logged_in_user_email' in saved_session:
                        st.session_state.logged_in_user_email = saved_session['logged_in_user_email']
                    print("Loaded session state from MongoDB")
            else:
                print("No session state found in MongoDB")
        else:
            print("Session state collection not available")
    except Exception as e:
        st.warning(f"Could not load data from MongoDB: {e}")
        print(f"MongoDB load error: {e}")

# ------------------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------------------
def save_session_state():
    """Save the current session state to MongoDB"""
    # Save to MongoDB if available
    if MONGO_AVAILABLE and client is not None and session_state_collection is not None:
        try:
            # Create a document with the session state values we want to persist
            session_doc = {}
            if 'user_type' in st.session_state:
                session_doc['user_type'] = st.session_state.user_type
            if 'logged_in_user_email' in st.session_state:
                session_doc['logged_in_user_email'] = st.session_state.logged_in_user_email
            
            # Use upsert to update if exists or insert if new
            # We'll use a fixed ID to ensure we only have one session state document
            session_doc_with_id = {"_id": "current_session", **session_doc}
            result = session_state_collection.replace_one({"_id": "current_session"}, session_doc_with_id, upsert=True)
            print(f"MongoDB session state save result: {result}")
        except Exception as e:
            print(f"Could not save session state to MongoDB: {e}")


def save_teacher_profile(profile):
    st.session_state.teacher_profile = profile
    
    # Save to MongoDB if available
    if MONGO_AVAILABLE and client is not None and teacher_profiles_collection is not None:
        try:
            # Use upsert to update if exists or insert if new
            # We'll use a fixed ID to ensure we only have one teacher profile
            profile_with_id = {"_id": "teacher_profile", **profile}
            result = teacher_profiles_collection.replace_one({"_id": "teacher_profile"}, profile_with_id, upsert=True)
            print(f"MongoDB teacher profile save result: {result}")
        except Exception as e:
            st.warning(f"Could not save teacher profile to MongoDB: {e}")
            print(f"MongoDB teacher profile save error: {e}")

def save_uploaded_pdf(filename, file_data):
    """Save uploaded PDF information"""
    # Find the maximum existing ID to generate a new unique ID
    max_id = 0
    for pdf in st.session_state.uploaded_pdfs:
        if pdf["id"] > max_id:
            max_id = pdf["id"]
    
    pdf_info = {
        "id": max_id + 1,
        "filename": filename,
        "upload_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "file_data": file_data  # This will be base64 encoded data
    }
    st.session_state.uploaded_pdfs.append(pdf_info)
    
    # Save to MongoDB if available
    if MONGO_AVAILABLE and client is not None and uploaded_pdfs_collection is not None:
        try:
            # Use upsert to update if exists or insert if new
            result = uploaded_pdfs_collection.replace_one({"filename": filename}, pdf_info, upsert=True)
            print(f"MongoDB uploaded PDF save result: {result}")
        except Exception as e:
            st.warning(f"Could not save uploaded PDF to MongoDB: {e}")
            print(f"MongoDB uploaded PDF save error: {e}")

def add_student(name, email, grade):
    # Find the maximum existing ID to generate a new unique ID
    max_id = 0
    for student in st.session_state.students:
        if student["id"] > max_id:
            max_id = student["id"]
    
    student = {
        "id": max_id + 1,
        "name": name,
        "email": email,
        "grade": grade,
        "enrolled_date": datetime.now().strftime("%Y-%m-%d")
    }
    st.session_state.students.append(student)
    
    # Save to MongoDB if available
    if MONGO_AVAILABLE and client is not None and students_collection is not None:
        try:
            # Use upsert to update if exists or insert if new
            result = students_collection.replace_one({"email": email}, student, upsert=True)
            print(f"MongoDB student save result: {result}")
        except Exception as e:
            st.warning(f"Could not save student to MongoDB: {e}")
            print(f"MongoDB student save error: {e}")
    
    # Auto-register student with default credentials
    # Password format: Student name with first letter capitalized + "2025"
    password = name.capitalize() + "@2025"
    register_user(email, password, "Student")

def save_generated_content(title, content, content_type):
    # Find the maximum existing ID to generate a new unique ID
    max_id = 0
    for item in st.session_state.generated_content:
        if item["id"] > max_id:
            max_id = item["id"]
    
    item = {
        "id": max_id + 1,
        "title": title,
        "content": content,
        "type": content_type,
        "created_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    st.session_state.generated_content.append(item)
    
    # Save to MongoDB if available
    if MONGO_AVAILABLE and client is not None and content_collection is not None:
        try:
            # Use upsert to update if exists or insert if new
            result = content_collection.replace_one({"title": title, "type": content_type}, item, upsert=True)
            print(f"MongoDB content save result: {result}")
        except Exception as e:
            st.warning(f"Could not save content to MongoDB: {e}")
            print(f"MongoDB content save error: {e}")
    
    # Save processed textbooks in teacher profile and to MongoDB
    if content_type in ["Classification", "MCQ", "Worksheet", "Flashcard"]:
        # Find the maximum existing ID for textbooks
        max_textbook_id = 0
        for textbook in st.session_state.processed_textbooks:
            if textbook["id"] > max_textbook_id:
                max_textbook_id = textbook["id"]
        
        textbook_item = {
            "id": max_textbook_id + 1,
            "title": title,
            "type": content_type,
            "created_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "content": content
        }
        # Check if item already exists to avoid duplicates
        existing_ids = [item["id"] for item in st.session_state.processed_textbooks]
        if textbook_item["id"] not in existing_ids:
            st.session_state.processed_textbooks.append(textbook_item)
            
            # Save to MongoDB if available
            if MONGO_AVAILABLE and client is not None and processed_textbooks_collection is not None:
                try:
                    result = processed_textbooks_collection.replace_one(
                        {"title": title, "type": content_type}, 
                        textbook_item, 
                        upsert=True
                    )
                    print(f"MongoDB processed textbook save result: {result}")
                except Exception as e:
                    st.warning(f"Could not save processed textbook to MongoDB: {e}")
                    print(f"MongoDB processed textbook save error: {e}")

def assign_content_to_student(content_id, student_id, due_date):
    # Find the maximum existing ID to generate a new unique ID
    max_id = 0
    for assignment in st.session_state.assignments:
        if assignment["id"] > max_id:
            max_id = assignment["id"]
    
    assignment = {
        "id": max_id + 1,
        "content_id": content_id,
        "student_id": student_id,
        "due_date": due_date,
        "assigned_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "Assigned"
    }
    st.session_state.assignments.append(assignment)
    
    # Save to MongoDB if available
    if MONGO_AVAILABLE and client is not None and assignments_collection is not None:
        try:
            # Use upsert to update if exists or insert if new
            result = assignments_collection.replace_one(
                {"content_id": content_id, "student_id": student_id}, 
                assignment, 
                upsert=True
            )
            print(f"MongoDB assignment save result: {result}")
        except Exception as e:
            st.warning(f"Could not save assignment to MongoDB: {e}")
            print(f"MongoDB assignment save error: {e}")

def is_valid_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def is_strong_password(password):
    """Check if password meets requirements: 
    - At least 8 characters
    - Contains uppercase letter
    - Contains lowercase letter
    - Contains digit
    - Contains special character"""
    if len(password) < 8:
        return False
    if not re.search(r'[A-Z]', password):
        return False
    if not re.search(r'[a-z]', password):
        return False
    if not re.search(r'\d', password):
        return False
    if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:\"\\|,.<>/?]', password):
        return False
    return True

def register_user(email, password, user_type):
    """Register a new user"""
    # Check if user already exists
    for user in st.session_state.registered_users:
        if user['email'] == email:
            return False  # User already exists
    
    # Add new user
    user = {
        "email": email,
        "password": password,  # In a real app, this should be hashed
        "user_type": user_type,
        "registered_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    st.session_state.registered_users.append(user)
    
    # Save to MongoDB if available
    if MONGO_AVAILABLE and client is not None and users_collection is not None:
        try:
            # Use upsert to update if exists or insert if new
            result = users_collection.replace_one({"email": email}, user, upsert=True)
            print(f"MongoDB user save result: {result}")
        except Exception as e:
            st.warning(f"Could not save user to MongoDB: {e}")
            print(f"MongoDB user save error: {e}")
    
    return True

# ------------------------------------------------------
# AUTHENTICATION🏫
# ------------------------------------------------------
def show_login_page():
    st.markdown("<h1 class='main-title fade-in'>Sahayak+  - <b>The AI That Reads Between the Lines</b></h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; font-size:18px; color: white;' class='fade-in'>AI-Powered Educational Content Generator</p>", unsafe_allow_html=True)
    
    # Check if user wants to register
    if 'show_registration' not in st.session_state:
        st.session_state.show_registration = False
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("<div class='card fade-in'>🏫Department Of AI&ML🏫</div>", unsafe_allow_html=True)
        
        # Toggle between login and registration
        if st.session_state.show_registration:
            st.subheader("📝 Register New Account")
            
            user_type = st.selectbox("Select User Type", ["Teacher"])  # Only teachers can register
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            
            if st.button("Register", key="register_btn", use_container_width=True):
                # Validate inputs
                if not email or not password or not confirm_password:
                    st.warning("Please fill all fields")
                elif not is_valid_email(email):
                    st.warning("Please enter a valid email address")
                elif password != confirm_password:
                    st.warning("Passwords do not match")
                elif not is_strong_password(password):
                    st.warning("Password must be at least 8 characters and contain uppercase, lowercase, digit, and special character")
                else:
                    # Register user
                    registration_result = register_user(email, password, user_type)
                    if registration_result:
                        st.success("Registration successful! You can now login.")
                        st.session_state.show_registration = False
                        st.rerun()
                    else:
                        st.warning("Registration failed. Email already registered.")
            
            if st.button("Back to Login", key="back_to_login_btn", use_container_width=True):
                st.session_state.show_registration = False
                st.rerun()
        
        else:
            st.subheader("🔐 Login")
            
            user_type = st.selectbox("Select User Type", ["Teacher", "Student"])
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            
            if st.button("Login", key="login_btn", use_container_width=True):
                # Validate inputs
                if not email or not password:
                    st.warning("Please fill all fields")
                elif not is_valid_email(email):
                    st.warning("Please enter a valid email address")
                else:
                    # Check if user exists
                    user_found = False
                    for user in st.session_state.registered_users:
                        # Safely check if user_type field exists
                        if user['email'] == email and user.get('user_type') == user_type and user['password'] == password:
                            user_found = True
                            break
                    
                    # Special case for demo/debug users
                    if user_type == "Student" and email == "debug@student.com" and password == "Debug@123":
                        user_found = True
                        # Auto-register if not exists
                        register_user(email, password, "Student")
                    
                    if user_found:
                        st.session_state.user_type = user_type
                        st.session_state.logged_in_user_email = email  # Store the logged in user's email
                        save_session_state()  # Save session state to MongoDB
                        st.success(f"Welcome, {user_type}!")
                        st.rerun()
                    else:
                        st.warning("Invalid email or password")
            
            if st.button("Create New Account", key="register_btn", use_container_width=True):
                st.session_state.show_registration = True
                st.rerun()
        
        st.markdown("</div>", unsafe_allow_html=True)

# ------------------------------------------------------
# TEACHER DASHBOARD
# ------------------------------------------------------
def show_teacher_dashboard():
    st.markdown("<h1 class='main-title fade-in'>Sahayak+  - Teacher Dashboard</h1>", unsafe_allow_html=True)
    
    # Check if teacher profile is complete
    teacher_profile = st.session_state.teacher_profile
    is_profile_complete = (
        teacher_profile.get("name") and 
        teacher_profile.get("email") and 
        teacher_profile.get("subject") and 
        teacher_profile.get("school")
    )
    
    # If profile is not complete, show profile section first
    if not is_profile_complete:
        show_profile_section()
        st.info("Please complete your profile to access other features.")
        return
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("<div class='card'>👨‍🏫Teacher Dashboard</div>", unsafe_allow_html=True)
        st.subheader("🧭 Navigation")
        menu = st.radio(
            "Select Section",
            ["Profile", "Students", "Content Generator", "Assignments", "Analytics", "Source", "Explanation Generator"]
        )
        st.markdown("</div>", unsafe_allow_html=True)
        
        if st.button("Logout", key="logout_btn"):
            st.session_state.user_type = None
            st.session_state.logged_in_user_email = None  # Clear the logged in user's email
            save_session_state()  # Clear session state in MongoDB
            st.rerun()
    
    # Profile Section
    if menu == "Profile":
        show_profile_section()
    
    # Students Section
    elif menu == "Students":
        show_students_section()
    
    # Content Generator Section
    elif menu == "Content Generator":
        show_content_generator_section()
    
    # Assignments Section
    elif menu == "Assignments":
        show_assignments_section()
    
    # Analytics Section
    elif menu == "Analytics":
        show_analytics_section()
    
    # Source Section
    elif menu == "Source":
        show_source_section()
    
    # Explanation Generator Section
    elif menu == "Explanation Generator":
        show_explanation_generator_section()
    
    # Footer
    

def show_profile_section():
    st.markdown("<div class='card fade-in'></div>", unsafe_allow_html=True)
    st.subheader("👨‍🏫 Teacher Profile")
    
    col1, col2 = st.columns(2)
    
    with col1:
        name = st.text_input("Full Name", value=st.session_state.teacher_profile.get("name", ""))
        email = st.text_input("Email", value=st.session_state.teacher_profile.get("email", ""))
        subject = st.text_input("Subject", value=st.session_state.teacher_profile.get("subject", ""))
    
    with col2:
        school = st.text_input("School", value=st.session_state.teacher_profile.get("school", ""))
        grade = st.text_input("Grade/Class", value=st.session_state.teacher_profile.get("grade", ""))
        experience = st.slider("Years of Experience", 0, 40, value=st.session_state.teacher_profile.get("experience", 5))
    
    if st.button("Save Profile", key="save_profile_btn"):
        profile = {
            "name": name,
            "email": email,
            "subject": subject,
            "school": school,
            "grade": grade,
            "experience": experience
        }
        save_teacher_profile(profile)
        st.success("Profile saved successfully!")
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Display processed textbooks
    if st.session_state.processed_textbooks:
        st.markdown("<div class='card fade-in'>", unsafe_allow_html=True)
        st.subheader("📚 Processed Textbooks")
        st.markdown("These textbooks have been processed and saved for future use:")
        
        for textbook in st.session_state.processed_textbooks:
            with st.expander(f"📖 {textbook['title']} ({textbook['type']}) - {textbook['created_date']}"):
                st.markdown(f"**Type:** {textbook['type']}")
                st.markdown(f"**Processed on:** {textbook['created_date']}")
                st.text_area("Content:", textbook["content"], height=200, key=f"textbook_{textbook['id']}")
                
                # Download button for the textbook content
                filename = f"{textbook['title'].replace(' ', '_')}_{textbook['type']}.txt"
                st.download_button(
                    "⬇ Download Content",
                    textbook["content"],
                    filename,
                    key=f"download_{textbook['id']}"
                )
        
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div class='card fade-in'>", unsafe_allow_html=True)
        st.subheader("📚 Processed Textbooks")
        st.info("No textbooks have been processed yet. Generate content from PDFs to save them here.")
        st.markdown("</div>", unsafe_allow_html=True)

def show_students_section():
    st.markdown("<div class='card fade-in'></div>", unsafe_allow_html=True)
    st.subheader("👥 Student Management")
    
    # Add new student
    with st.expander("➕ Add New Student", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            student_name = st.text_input("Student Name")
        
        with col2:
            student_email = st.text_input("Student Email")
        
        with col3:
            student_grade = st.text_input("Grade/Class")
        
        if st.button("Add Student", key="add_student_btn"):
            if student_name and student_email and student_grade:
                # Validate email format
                if is_valid_email(student_email):
                    add_student(student_name, student_email, student_grade)
                    # Show auto-generated credentials
                    auto_password = student_name.capitalize() + "@2025"
                    st.success(f"Student {student_name} added successfully!")
                    st.info(f"Login credentials for {student_name}:\n\n**Email:** {student_email}\n**Password:** {auto_password}")
                else:
                    st.warning("Please enter a valid email address")
            else:
                st.warning("Please fill all fields")
    
    # Display students
    if st.session_state.students:
        st.markdown("### 📋 Student List")
        
        # Convert students to DataFrame for better display
        df_students = pd.DataFrame(st.session_state.students)
        st.dataframe(df_students[["id", "name", "email", "grade", "enrolled_date"]], 
                     use_container_width=True)
        
        # Show credentials for selected student
        st.markdown("### 🔐 Student Credentials")
        # Create a stable key for the selectbox by using a fixed list of options
        student_options = [f"{s['name']} ({s['email']})" for s in st.session_state.students]
        selected_student_id = st.selectbox(
            "Select student to view credentials",
            student_options,
            key="student_credentials_selectbox"  # Add a fixed key to prevent re-rendering issues
        )
        
        if selected_student_id:
            # Extract student name and email from selection
            student_name = selected_student_id.split(" (")[0]
            student_email = selected_student_id.split(" (")[1].rstrip(")")
            
            # Find student in list
            selected_student = next((s for s in st.session_state.students if s["email"] == student_email), None)
            if selected_student:
                auto_password = selected_student["name"].capitalize() + "@2025"
                st.info(f"**Email:** {student_email}\n\n**Password:** {auto_password}")
    else:
        st.info("No students added yet. Start by adding students above.")
    
    st.markdown("</div>", unsafe_allow_html=True)

def show_content_generator_section():
    st.markdown("<div class='card fade-in'>", unsafe_allow_html=True)
    st.subheader("🤖 AI Content Generator")
    
    # Tabs for different content types
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📤 Upload PDF", "📚 Select Textbook", "🧠 MCQ Generator", "📋 Worksheet Generator", "🃏 Flashcard Generator", "📖 Explanation Generator"])
    
    with tab6:
        st.subheader("📖 Topic Explanation Generator")
        st.markdown("""
        Generate detailed explanations or stories on any topic in different lengths.
        Simply enter a topic and select the desired length of explanation.
        """, unsafe_allow_html=True)
        
        # Input fields for explanation generation
        topic = st.text_input("Enter the topic you want to explain", placeholder="e.g., Photosynthesis, World War II, Quadratic Equations")
        
        col1, col2 = st.columns(2)
        with col1:
            explanation_length = st.radio(
                "Select explanation length",
                ["Short (100-200 words)", "Moderate (300-500 words)", "Long (600+ words)"]
            )
        with col2:
            explanation_type = st.radio(
                "Select explanation type",
                ["Explanation", "Story", "Both"]
            )
        
        if st.button("Generate Explanation", key="generate_explanation_btn"):
            if topic:
                with st.spinner("Generating explanation using Gemini..."):
                    # Create a prompt based on user selections
                    length_desc = {
                        "Short (100-200 words)": "brief and concise, around 100-200 words",
                        "Moderate (300-500 words)": "moderate length, around 300-500 words",
                        "Long (600+ words)": "detailed and comprehensive, 600+ words"
                    }
                    
                    type_desc = {
                        "Explanation": "explanation",
                        "Story": "story narrative",
                        "Both": "both explanation and story narrative"
                    }
                    
                    explanation_prompt = f"""
                    You are an expert educator creating educational content.
                    
                    Please provide a {length_desc.get(explanation_length, 'moderate')} {type_desc.get(explanation_type, 'explanation')} on the topic: "{topic}".
                    
                    Requirements:
                    - Make it engaging and educational
                    - Use clear, simple language
                    - Include key facts and important details
                    - Organize information logically
                    - If creating a story, make it factual and educational
                    - If creating both, clearly separate the explanation and story sections
                    
                    Format the response in plain text without markdown.
                    """
                    
                    try:
                        # Generate response using the existing model
                        response = model.generate_content([explanation_prompt])
                        explanation_content = response.text
                        
                        st.success("Explanation Generated Successfully ✔")
                        st.text_area("Generated Explanation", explanation_content, height=400)
                        
                        # Save generated content
                        length_key = explanation_length.split()[0]  # Get Short/Moderate/Long
                        type_key = explanation_type  # Get Explanation/Story/Both
                        save_generated_content(f"{topic} - {length_key} {type_key}", explanation_content, "Explanation")
                        
                        # Save as text file
                        filename = f"{topic.replace(' ', '_')}_{length_key}_{type_key}.txt".lower()
                        with open(filename, "w", encoding="utf-8") as f:
                            f.write(explanation_content)
                        
                        st.download_button(
                            "⬇ Download Explanation",
                            open(filename, "rb"),
                            filename
                        )
                    except Exception as e:
                        st.error(f"Error generating explanation: {e}")
                        print(f"Explanation generation error: {e}")
            else:
                st.warning("Please enter a topic to generate an explanation.")
    
    with tab1:
        uploaded = st.file_uploader("Upload textbook PDF", type=["pdf"])
        
        if uploaded:
            st.success("📄 PDF Uploaded Successfully!")
            
            # Save PDF information
            import base64
            pdf_data = base64.b64encode(uploaded.getvalue()).decode()
            save_uploaded_pdf(uploaded.name, pdf_data)
            
            text = extract_pdf_text(uploaded)
            st.session_state.extracted_text = text
            
            with st.expander("📌 Extracted Text Preview"):
                st.text_area("", text[:3000] + "\n...(trimmed)...", height=200)
            
            # Classification
            st.subheader("🔍 Content Classification")
            if st.button("Run Classification", key="classify_btn"):
                with st.spinner("Classifying content using Gemini…"):
                    response = model.generate_content([GEMINI_PROMPT, text])
                    classified_content = response.text
                
                st.success("Classification Complete ✔")
                # Display as formatted text
                st.text_area("Classified Content", classified_content, height=300)
                
                # Save generated content
                save_generated_content("Content Classification", classified_content, "Classification")
                
                # Save as text file
                with open("classified.txt", "w", encoding="utf-8") as f:
                    f.write(classified_content)
                
                st.download_button(
                    "⬇ Download Classified Text",
                    open("classified.txt", "rb"),
                    "classified.txt"
                )
    
    with tab2:
        st.subheader("📚 Select Previously Uploaded Textbook")
        
        if st.session_state.uploaded_pdfs:
            # Create a selection dropdown for uploaded PDFs
            pdf_options = [pdf["filename"] for pdf in st.session_state.uploaded_pdfs]
            selected_pdf_name = st.selectbox("Select a textbook", pdf_options)
            
            if selected_pdf_name:
                # Find the selected PDF
                selected_pdf = next((pdf for pdf in st.session_state.uploaded_pdfs if pdf["filename"] == selected_pdf_name), None)
                
                if selected_pdf:
                    st.success(f"Selected textbook: {selected_pdf['filename']}")
                    st.markdown(f"**Upload Date:** {selected_pdf['upload_date']}")
                    
                    # Decode and extract text from the selected PDF
                    try:
                        import base64
                        pdf_bytes = base64.b64decode(selected_pdf["file_data"])
                        
                        # Save to a temporary file to extract text
                        with open("temp_selected_pdf.pdf", "wb") as f:
                            f.write(pdf_bytes)
                        
                        # Extract text
                        with open("temp_selected_pdf.pdf", "rb") as f:
                            text = extract_pdf_text(f)
                            st.session_state.extracted_text = text
                        
                        # Clean up temporary file
                        os.remove("temp_selected_pdf.pdf")
                        
                        with st.expander("📌 Extracted Text Preview"):
                            st.text_area("", text[:3000] + "\n...(trimmed)...", height=200)
                        
                        # Classification button
                        st.subheader("🔍 Content Classification")
                        if st.button("Run Classification on Selected Textbook", key="classify_selected_btn"):
                            with st.spinner("Classifying content using Gemini…"):
                                response = model.generate_content([GEMINI_PROMPT, text])
                                classified_content = response.text
                            
                            st.success("Classification Complete ✔")
                            # Display as formatted text
                            st.text_area("Classified Content", classified_content, height=300)
                            
                            # Save generated content
                            save_generated_content(f"Content Classification - {selected_pdf_name}", classified_content, "Classification")
                            
                            # Save as text file
                            with open("classified.txt", "w", encoding="utf-8") as f:
                                f.write(classified_content)
                            
                            st.download_button(
                                "⬇ Download Classified Text",
                                open("classified.txt", "rb"),
                                "classified.txt"
                            )
                    except Exception as e:
                        st.error(f"Error processing selected PDF: {e}")
        else:
            st.info("No textbooks have been uploaded yet. Please upload a PDF in the 'Upload PDF' tab first.")
    
    with tab3:
        # Use extracted text from session state
        text = st.session_state.extracted_text
        
        if text:  # Check if text has content
            st.subheader("🧠 MCQ Generator")
            # Add option to generate with or without answers
            mcq_option = st.radio("Generate MCQs", ["With Answers", "Without Answers"], horizontal=True)
            
            # Add option to select number of questions with keyboard input
            num_questions = st.number_input("Number of MCQs", min_value=5, max_value=50, value=20, step=1)
            
            if st.button("Generate MCQs", key="mcq_btn"):
                with st.spinner("Generating MCQs using Gemini…"):
                    # Modify prompt based on selected option and number of questions
                    if mcq_option == "Without Answers":
                        # Create a modified prompt for MCQs without answers
                        no_answer_prompt = f"""Generate {num_questions} MCQs chapter-wise WITHOUT including the correct answers.
Format:
Chapter Title:
1) Question?
a) opt1
b) opt2
c) opt3
d) opt4
(Do NOT include the correct answer)
"""
                        response = model.generate_content([no_answer_prompt, text])
                    else:
                        # Modify the original prompt to include number of questions
                        modified_prompt = f"""Generate {num_questions} MCQs chapter-wise.
Format:
Chapter Title:
1) Question?
a) opt1
b) opt2
c) opt3
d) opt4
Correct answer: a
"""
                        response = model.generate_content([modified_prompt, text])
                    mcqs = response.text
                
                st.success("MCQs Generated Successfully ✔")
                st.text_area("Generated MCQs", mcqs, height=300)
                
                # Save generated content
                option_text = "Without Answers" if mcq_option == "Without Answers" else "With Answers"
                save_generated_content(f"MCQs ({num_questions} questions, {option_text})", mcqs, "MCQ")
                
                with open("mcqs.txt", "w", encoding="utf-8") as f:
                    f.write(mcqs)
                
                st.download_button(
                    "⬇ Download MCQs",
                    open("mcqs.txt", "rb"),
                    "mcqs.txt"
                )
        else:
            st.warning("Please upload a PDF first in the 'Upload PDF' tab or select a previously uploaded textbook")
    
    with tab4:
        # Use extracted text from session state
        text = st.session_state.extracted_text
        
        if text:  # Check if text has content
            st.subheader("📋 Worksheet Generator")
            # Add option to generate with or without answers
            worksheet_option = st.radio("Generate Worksheet", ["With Answers", "Without Answers"], horizontal=True)
            
            # Add options to select number of questions for each type with keyboard input
            st.markdown("### Question Count Settings")
            col1, col2, col3 = st.columns(3)
            with col1:
                num_mcqs = st.number_input("MCQs", min_value=5, max_value=50, value=20, step=1)
            with col2:
                num_short = st.number_input("Short Answer Questions", min_value=5, max_value=30, value=15, step=1)
            with col3:
                num_long = st.number_input("Long Answer Questions", min_value=3, max_value=20, value=10, step=1)
            
            if st.button("Generate Worksheet", key="worksheet_btn"):
                with st.spinner("Generating Complete Worksheet using Gemini…"):
                    # Modify prompt based on selected option and number of questions
                    if worksheet_option == "Without Answers":
                        # Create a modified prompt for worksheets without answers
                        no_answer_prompt = f"""You are an expert educator creating comprehensive worksheets from textbook content.

Create a complete educational worksheet containing:
1. MULTIPLE CHOICE QUESTIONS ({num_mcqs} MCQs):
- Chapter-wise organization
- Each with 4 options (Do NOT include the correct answer)

2. SHORT ANSWER QUESTIONS ({num_short} questions):
- Based on key concepts from the textbook
- Require brief, focused responses

3. LONG ANSWER QUESTIONS ({num_long} questions):
- Based on important themes and concepts
- Require detailed, explanatory responses

Format the output clearly with headings for each section.
"""
                        response = model.generate_content([no_answer_prompt, text])
                    else:
                        # Create a modified prompt for worksheets with answers
                        with_answer_prompt = f"""You are an expert educator creating comprehensive worksheets from textbook content.

Create a complete educational worksheet containing:
1. MULTIPLE CHOICE QUESTIONS ({num_mcqs} MCQs):
- Chapter-wise organization
- Each with 4 options
- Include the correct answer for each question

2. SHORT ANSWER QUESTIONS ({num_short} questions):
- Based on key concepts from the textbook
- Include brief answer guidelines

3. LONG ANSWER QUESTIONS ({num_long} questions):
- Based on important themes and concepts
- Include detailed answer guidelines

Format the output clearly with headings for each section.
"""
                        response = model.generate_content([with_answer_prompt, text])
                    worksheet = response.text
                
                st.success("Worksheet Generated Successfully ✔")
                st.text_area("Generated Worksheet", worksheet, height=300)
                
                # Save generated content
                option_text = "Without Answers" if worksheet_option == "Without Answers" else "With Answers"
                save_generated_content(f"Worksheet (MCQs:{num_mcqs}, Short:{num_short}, Long:{num_long}, {option_text})", worksheet, "Worksheet")
                
                with open("worksheet.txt", "w", encoding="utf-8") as f:
                    f.write(worksheet)
                
                st.download_button(
                    "⬇ Download Worksheet",
                    open("worksheet.txt", "rb"),
                    "worksheet.txt"
                )
        else:
            st.warning("Please upload a PDF first in the 'Upload PDF' tab or select a previously uploaded textbook")
    
    with tab5:
        # Use extracted text from session state
        text = st.session_state.extracted_text
        
        if text:  # Check if text has content
            st.subheader("🃏 Flashcard Generator")
            
            # Add option to select number of flashcards with keyboard input
            num_flashcards = st.number_input("Number of Flashcards", min_value=5, max_value=50, value=20, step=1)
            
            if st.button("Generate Flashcards", key="flashcard_btn"):
                with st.spinner("Generating Flashcards using Gemini…"):
                    # Create a prompt for flashcard generation
                    flashcard_prompt = f"""You are an expert educator creating flashcards from textbook content.

Create {num_flashcards} educational flashcards that help students learn and memorize key concepts.

Format each flashcard as:
**Question:** [Clear question based on textbook content]
**Answer:** [Concise, informative answer]

Requirements:
- Focus on important terms, concepts, and facts from the textbook
- Make questions clear and specific
- Keep answers concise but informative
- Ensure each flashcard covers a distinct concept
- Organize flashcards by chapter or topic when possible

Generate exactly {num_flashcards} flashcards.
"""
                    response = model.generate_content([flashcard_prompt, text])
                    flashcards = response.text
                
                st.success("Flashcards Generated Successfully ✔")
                st.text_area("Generated Flashcards", flashcards, height=300)
                
                # Save generated content
                save_generated_content(f"Flashcards ({num_flashcards} cards)", flashcards, "Flashcard")
                
                with open("flashcards.txt", "w", encoding="utf-8") as f:
                    f.write(flashcards)
                
                st.download_button(
                    "⬇ Download Flashcards",
                    open("flashcards.txt", "rb"),
                    "flashcards.txt"
                )
        else:
            st.warning("Please upload a PDF first in the 'Upload PDF' tab or select a previously uploaded textbook")
    
    st.markdown("</div>", unsafe_allow_html=True)

def show_assignments_section():
    st.markdown("<div class='card fade-in'><b>👨‍🏫Department Of AI & ML👨‍🏫</b></div>", unsafe_allow_html=True)
    st.subheader("📝 Content Assignment")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Select content (exclude flashcards from assignments)
        # Filter content based on whether it should be assigned as assignment or resource
        content_options = []
        for content in st.session_state.generated_content:
            # Only include content that should be assigned as assignments (without answers)
            if content['type'] in ['MCQ', 'Worksheet'] and 'Without Answers' in content['title']:
                content_options.append(f"{content['title']} ({content['type']})")
            # Classification can be assigned as either
            elif content['type'] == 'Classification':
                content_options.append(f"{content['title']} ({content['type']})")
        
        if content_options:
            selected_content = st.selectbox("Select Content to Assign as Assignment", content_options)
            # Find the actual content ID
            content_id = None
            for i, content in enumerate(st.session_state.generated_content):
                content_label = f"{content['title']} ({content['type']})"
                if content_label == selected_content:
                    content_id = i + 1
                    break
        else:
            st.warning("No assignable content available. Generate content without answers to assign as assignments.")
            content_id = None
    
    with col2:
        # Select student
        student_options = [f"{student['name']} ({student['email']})" for student in st.session_state.students]
        if student_options:
            selected_student = st.selectbox("Select Student", student_options)
            student_id = student_options.index(selected_student) + 1 if selected_student else None
        else:
            st.warning("No students available. Add students first.")
            student_id = None
    
    with col3:
        due_date = st.date_input("Due Date")
    
    if st.button("Assign Content", key="assign_btn"):
        if content_id and student_id:
            assign_content_to_student(content_id, student_id, str(due_date))
            st.success("Content assigned successfully!")
        else:
            st.warning("Please select both content and student")
    
    # Display assignments with evaluation features
    if st.session_state.assignments:
        st.markdown("### 📋 Current Assignments")
        
        # Convert assignments to DataFrame for better display
        df_assignments = pd.DataFrame(st.session_state.assignments)
        
        # Add content and student details
        df_assignments["content_title"] = df_assignments["content_id"].apply(
            lambda x: st.session_state.generated_content[x-1]["title"] if x <= len(st.session_state.generated_content) else "Unknown"
        )
        df_assignments["student_name"] = df_assignments["student_id"].apply(
            lambda x: st.session_state.students[x-1]["name"] if x <= len(st.session_state.students) else "Unknown"
        )
        
        # Display assignments table
        st.dataframe(df_assignments[["id", "content_title", "student_name", "assigned_date", "due_date", "status"]], 
                     use_container_width=True)
        
        # Assignment details and evaluation
        st.markdown("### 📝 Assignment Details & Evaluation")
        selected_assignment_id = st.selectbox(
            "Select Assignment to View Details",
            df_assignments["id"].tolist()
        )
        
        if selected_assignment_id:
            assignment = next((a for a in st.session_state.assignments if a["id"] == selected_assignment_id), None)
            if assignment:
                content = st.session_state.generated_content[assignment["content_id"]-1] if assignment["content_id"] <= len(st.session_state.generated_content) else None
                student = st.session_state.students[assignment["student_id"]-1] if assignment["student_id"] <= len(st.session_state.students) else None
                
                if content and student:
                    st.markdown(f"**Assignment:** {content['title']}")
                    st.markdown(f"**Student:** {student['name']} ({student['email']})")
                    st.markdown(f"**Status:** {assignment['status']}")
                    
                    # Show quiz results if available
                    result_key = f"quiz_result_{assignment['id']}"
                    if result_key in st.session_state:
                        result = st.session_state[result_key]
                        st.markdown(f"### 📊 Quiz Results")
                        st.markdown(f"**Score:** {result['correct']}/{result['total']} ({result['score']:.1f}%)")
                        if result['score'] >= 80:
                            st.success("Excellent work! 🎉")
                        elif result['score'] >= 60:
                            st.info("Good job! 👍")
                        else:
                            st.warning("Keep practicing! 💪")
                    else:
                        # Check if this is an MCQ without answers (auto-graded by AI)
                        if "MCQ" in content['type'] and "Without Answers" in content['title']:
                            st.markdown("### 🤖 AI Auto-Evaluated Quiz")
                            st.info("This MCQ was generated without answers and has been auto-evaluated by AI.")
                            
                            # Show student's answers and AI evaluation results if available
                            result_key = f"quiz_result_{assignment['id']}"
                            answers_key = f"quiz_answers_{assignment['id']}"
                            
                            if result_key in st.session_state:
                                result = st.session_state[result_key]
                                st.markdown(f"### 📊 Quiz Results")
                                st.markdown(f"**Score:** {result['correct']}/{result['total']} ({result['score']:.1f}%)")
                                if result['score'] >= 80:
                                    st.success("Excellent work! 🎉")
                                elif result['score'] >= 60:
                                    st.info("Good job! 👍")
                                else:
                                    st.warning("Keep practicing! 💪")
                                
                                # Show student's answers if available
                                if answers_key in st.session_state:
                                    student_answers = st.session_state[answers_key]
                                    st.markdown("**Student's Answers:**")
                                    for i, answer in enumerate(student_answers):
                                        if answer:
                                            st.markdown(f"Question {i+1}: {answer}")
                                        else:
                                            st.markdown(f"Question {i+1}: *No answer provided*")

                    # Show worksheet submission if available
                    submission_result_key = f"worksheet_result_{assignment['id']}"
                    if submission_result_key in st.session_state:
                        submission = st.session_state[submission_result_key]
                        if submission.get("submitted"):
                            st.markdown(f"### 📋 Worksheet Submission")
                            st.markdown(f"**Submitted on:** {submission['submitted_date']}")
                            st.markdown("**Student's Answers:**")
                            st.text_area("", submission['answers'], height=200, key=f"student_answers_{assignment['id']}")
                            
                            # Evaluation section for teachers
                            st.markdown("### 📝 Worksheet Evaluation")
                            evaluation_key = f"worksheet_evaluation_{assignment['id']}"
                            
                            # Initialize evaluation in session state if not exists
                            if evaluation_key not in st.session_state:
                                st.session_state[evaluation_key] = {
                                    "marks": 0,
                                    "feedback": "",
                                    "evaluated": False
                                }
                            
                            # Get current evaluation data
                            evaluation = st.session_state[evaluation_key]
                            
                            # Marks input
                            marks = st.number_input(
                                "Marks Awarded",
                                min_value=0,
                                max_value=100,
                                value=evaluation["marks"],
                                key=f"marks_{assignment['id']}"
                            )
                            
                            # Feedback input
                            feedback = st.text_area(
                                "Feedback for Student",
                                value=evaluation["feedback"],
                                height=100,
                                key=f"feedback_{assignment['id']}"
                            )
                            
                            # Save evaluation
                            if st.button("Save Evaluation", key=f"save_evaluation_{assignment['id']}"):
                                st.session_state[evaluation_key] = {
                                    "marks": marks,
                                    "feedback": feedback,
                                    "evaluated": True
                                }
                                
                                # Save evaluation to MongoDB if available
                                if MONGO_AVAILABLE and client:
                                    try:
                                        worksheet_evaluation = {
                                            "assignment_id": assignment['id'],
                                            "student_id": assignment['student_id'],
                                            "marks": marks,
                                            "feedback": feedback,
                                            "evaluated_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                        }
                                        if worksheet_evaluations_collection:
                                            worksheet_evaluations_collection.replace_one(
                                                {"assignment_id": assignment['id'], "student_id": assignment['student_id']}, 
                                                worksheet_evaluation, 
                                                upsert=True
                                            )
                                    except Exception as e:
                                        st.warning(f"Could not save worksheet evaluation to MongoDB: {e}")
                                
                                # Update assignment status in MongoDB if available
                                if MONGO_AVAILABLE and client:
                                    try:
                                        if assignments_collection:
                                            assignments_collection.update_one(
                                                {"id": assignment["id"]},
                                                {"$set": {"status": "Completed"}}
                                            )
                                    except Exception as e:
                                        st.warning(f"Could not update assignment status in MongoDB: {e}")
                                st.success("Assignment marked as completed!")
                                st.rerun()
                        else:
                            st.warning("Please wait for the student to submit the worksheet before evaluating.")
                    else:
                        # Check if this is a worksheet without answers (requires PDF submission)
                        if "Worksheet" in content['type'] and "Without Answers" in content['title']:
                            st.info("This worksheet was generated without answers. Students need to submit their answers as a PDF for manual evaluation.")
    else:
        st.info("No assignments available at the moment.")
    
    st.markdown("</div>", unsafe_allow_html=True)

def show_analytics_section():
    st.markdown("<div class='card fade-in'></div>", unsafe_allow_html=True)
    st.subheader("📈 Performance Analytics")
    
    # In a real application, we would identify the student by login session
    # For this demo, we'll show assignments for the first student in the list
    current_student_id = 1 if st.session_state.students else None
    
    # Filter assignments for current student
    student_assignments = [a for a in st.session_state.assignments if a["student_id"] == current_student_id] if current_student_id else []
    
    # Calculate completion statistics for this student
    total_assignments = len(student_assignments)
    completed_assignments = len([a for a in student_assignments if a["status"] == "Completed"])
    
    if total_assignments > 0:
        completion_rate = (completed_assignments / total_assignments) * 100
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Assignments", total_assignments)
        
        with col2:
            st.metric("Completed", completed_assignments)
        
        with col3:
            st.metric("Completion Rate", f"{completion_rate:.1f}%")
        
        # Progress bar
        st.progress(completion_rate / 100)
        
        # Performance analysis
        st.markdown("### 📊 Performance Analysis")
        
        # Calculate performance based on different content types
        mcq_assignments = [a for a in student_assignments if "MCQ" in st.session_state.generated_content[a["content_id"]-1]["type"]]
        worksheet_assignments = [a for a in student_assignments if "Worksheet" in st.session_state.generated_content[a["content_id"]-1]["type"]]
        other_assignments = [a for a in student_assignments if a not in mcq_assignments and a not in worksheet_assignments]
        
        mcq_completed = len([a for a in mcq_assignments if a["status"] == "Completed"])
        worksheet_completed = len([a for a in worksheet_assignments if a["status"] == "Completed"])
        other_completed = len([a for a in other_assignments if a["status"] == "Completed"])
        
        # Display performance by content type
        performance_data = {
            "Assignment Type": ["MCQs", "Worksheets", "Other"],
            "Total": [len(mcq_assignments), len(worksheet_assignments), len(other_assignments)],
            "Completed": [mcq_completed, worksheet_completed, other_completed]
        }
        
        performance_df = pd.DataFrame(performance_data)
        # Calculate completion rates
        performance_df["Completion Rate"] = performance_df.apply(
            lambda row: f"{row['Completed']}/{row['Total']} ({(row['Completed']/row['Total']*100):.1f}%)" if row['Total'] > 0 else "0/0 (0%)", 
            axis=1
        )
        
        st.dataframe(performance_df[["Assignment Type", "Completion Rate"]], use_container_width=True)
        
        # Overall performance score
        if total_assignments > 0:
            performance_score = (completed_assignments / total_assignments) * 100
            st.markdown(f"### 🏆 Overall Performance Score: {performance_score:.1f}%")
            
            # Performance feedback
            if performance_score >= 90:
                st.success("Excellent work! Keep up the great performance!")
            elif performance_score >= 75:
                st.info("Good job! You're doing well.")
            elif performance_score >= 50:
                st.warning("You're making progress. Try to complete more assignments.")
            else:
                st.error("You need to focus more on completing your assignments.")
    else:
        st.info("No progress data available yet. Complete some assignments to see your progress.")
    
    st.markdown("</div>", unsafe_allow_html=True)

def show_source_section():
    st.markdown("<div class='card fade-in'></div>", unsafe_allow_html=True)
    st.subheader("📚 Source Materials")
    
    if st.session_state.uploaded_pdfs:
        st.markdown("### Uploaded PDF Files")
        for pdf in st.session_state.uploaded_pdfs:
            with st.expander(f"📄 {pdf['filename']} (Uploaded: {pdf['upload_date']})", expanded=False):
                st.markdown(f"**Filename:** {pdf['filename']}")
                st.markdown(f"**Upload Date:** {pdf['upload_date']}")
                
                # Display PDF using base64 encoded data
                try:
                    import base64
                    pdf_display = f'<iframe src="data:application/pdf;base64,{pdf["file_data"]}" width="100%" height="600px"></iframe>'
                    st.markdown(pdf_display, unsafe_allow_html=True)
                except Exception as e:
                    st.warning(f"Could not display PDF: {e}")
    else:
        st.info("No PDF files have been uploaded yet.")
    
    st.markdown("</div>", unsafe_allow_html=True)

# ------------------------------------------------------
# EXPLANATION GENERATOR SECTION
# ------------------------------------------------------
def show_explanation_generator_section():
    st.markdown("<div class='card fade-in'><b>👨‍🏫Department Of AI & ML👨‍🏫</b></div>", unsafe_allow_html=True)
    st.subheader("📖 Topic Explanation Generator")
    st.markdown("""
    Generate detailed explanations or stories on any topic in different lengths.
    Simply enter a topic and select the desired length of explanation.
    """, unsafe_allow_html=True)
    
    # Input fields for explanation generation
    topic = st.text_input("Enter the topic you want to explain", placeholder="e.g., Photosynthesis, World War II, Quadratic Equations")
    
    col1, col2 = st.columns(2)
    with col1:
        explanation_length = st.radio(
            "Select explanation length",
            ["Short (100-200 words)", "Moderate (300-500 words)", "Long (600+ words)"]
        )
    with col2:
        explanation_type = st.radio(
            "Select explanation type",
            ["Explanation", "Story", "Both"]
        )
    
    if st.button("Generate Explanation", key="generate_explanation_btn_main"):
        if topic:
            with st.spinner("Generating explanation using Gemini..."):
                # Create a prompt based on user selections
                length_desc = {
                    "Short (100-200 words)": "brief and concise, around 100-200 words",
                    "Moderate (300-500 words)": "moderate length, around 300-500 words",
                    "Long (600+ words)": "detailed and comprehensive, 600+ words"
                }
                
                type_desc = {
                    "Explanation": "explanation",
                    "Story": "story narrative",
                    "Both": "both explanation and story narrative"
                }
                
                explanation_prompt = f"""
                You are an expert educator creating educational content.
                
                Please provide a {length_desc.get(explanation_length, 'moderate')} {type_desc.get(explanation_type, 'explanation')} on the topic: "{topic}".
                
                Requirements:
                - Make it engaging and educational
                - Use clear, simple language
                - Include key facts and important details
                - Organize information logically
                - If creating a story, make it factual and educational
                - If creating both, clearly separate the explanation and story sections
                
                Format the response in plain text without markdown.
                """
                
                try:
                    # Generate response using the existing model
                    response = model.generate_content([explanation_prompt])
                    explanation_content = response.text
                    
                    st.success("Explanation Generated Successfully ✔")
                    st.text_area("Generated Explanation", explanation_content, height=400)
                    
                    # Save generated content
                    length_key = explanation_length.split()[0]  # Get Short/Moderate/Long
                    type_key = explanation_type  # Get Explanation/Story/Both
                    save_generated_content(f"{topic} - {length_key} {type_key}", explanation_content, "Explanation")
                    
                    # Save as text file
                    filename = f"{topic.replace(' ', '_')}_{length_key}_{type_key}.txt".lower()
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(explanation_content)
                    
                    st.download_button(
                        "⬇ Download Explanation",
                        open(filename, "rb"),
                        filename
                    )
                except Exception as e:
                    st.error(f"Error generating explanation: {e}")
                    print(f"Explanation generation error: {e}")
        else:
            st.warning("Please enter a topic to generate an explanation.")
    
    st.markdown("</div>", unsafe_allow_html=True)

# ------------------------------------------------------
# QUIZ AND WORKSHEET EVALUATION FUNCTIONS
# ------------------------------------------------------
def parse_mcqs_without_answers(mcq_content):
    """Parse MCQ content and extract questions and options"""
    questions = []
    lines = mcq_content.split('\n')
    current_question = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check if this is a question line (starts with a number followed by parenthesis or period)
        if (line[0].isdigit() and (')' in line[:3] or '.' in line[:3])) or (line.startswith('(') and line[1].isdigit()):
            # Save previous question if exists
            if current_question:
                questions.append(current_question)
            
            # Start new question
            current_question = {
                "question": line,
                "options": []
            }
        # Check if this is an option line
        elif current_question and line.startswith(('a)', 'b)', 'c)', 'd)', 'A)', 'B)', 'C)', 'D)')):
            current_question["options"].append(line)
    
    # Add the last question if it exists
    if current_question:
        questions.append(current_question)
    
    return questions

def parse_mcqs_with_answers(mcq_content):
    """Parse MCQ content and extract questions, options, and correct answers"""
    questions = []
    lines = mcq_content.split('\n')
    current_question = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check if this is a question line (starts with a number followed by parenthesis or period)
        if (line[0].isdigit() and (')' in line[:3] or '.' in line[:3])) or (line.startswith('(') and line[1].isdigit()):
            # Save previous question if exists and has a correct answer
            if current_question and current_question.get('correct_answer'):
                questions.append(current_question)
            
            # Start new question
            current_question = {
                "question": line,
                "options": [],
                "correct_answer": None
            }
        # Check if this is an option line
        elif current_question and line.startswith(('a)', 'b)', 'c)', 'd)', 'A)', 'B)', 'C)', 'D)')):
            current_question["options"].append(line)
        # Check if this is the correct answer line
        elif current_question and (line.lower().startswith('correct answer:') or 
                                  line.lower().startswith('answer:') or
                                  'correct answer' in line.lower()):
            # Extract the correct answer letter
            line_lower = line.lower()
            if 'correct answer:' in line_lower:
                correct_option = line_lower.split('correct answer:')[-1].strip()
            elif 'answer:' in line_lower:
                correct_option = line_lower.split('answer:')[-1].strip()
            else:
                # Try to find the option letter in the line
                for char in line:
                    if char.lower() in ['a', 'b', 'c', 'd']:
                        correct_option = char.lower()
                        break
                else:
                    correct_option = None
            
            if correct_option and correct_option.lower() in ['a', 'b', 'c', 'd']:
                current_question["correct_answer"] = correct_option.lower()
    
    # Add the last question if it has a correct answer
    if current_question and current_question.get('correct_answer'):
        questions.append(current_question)
    
    return questions

def evaluate_mcq_quiz(questions, student_answers):
    """Evaluate MCQ quiz and return score"""
    if not questions or not student_answers:
        return 0, 0, 0
    
    correct_count = 0
    total_questions = len(questions)
    
    for i, (question, student_answer) in enumerate(zip(questions, student_answers)):
        if not student_answer:
            continue
            
        # Extract the option letter from student answer (e.g., "a) option text" -> "a")
        student_option = student_answer.split(')')[0].strip().lower() if ')' in student_answer else student_answer.strip().lower()
        
        # Compare with correct answer
        if student_option == question["correct_answer"]:
            correct_count += 1
    
    score = (correct_count / total_questions * 100) if total_questions > 0 else 0
    return score, correct_count, total_questions

# ------------------------------------------------------
# STUDENT DASHBOARD
# ------------------------------------------------------
def show_student_dashboard():
    st.markdown("<h1 class='main-title fade-in'>Sahayak+  - Student Dashboard</h1>", unsafe_allow_html=True)
    
    # Find the current student based on the logged in user's email
    current_student = None
    logged_in_email = st.session_state.get('logged_in_user_email')
    
    if logged_in_email and st.session_state.students:
        # Find the student record that matches the logged in user's email
        for student in st.session_state.students:
            if student.get('email') == logged_in_email:
                current_student = student
                break
    
    if not current_student:
        st.warning("No student data found. Please contact your teacher.")
        return
    
    st.markdown(f"<h3>Welcome, {current_student['name']}!</h3>", unsafe_allow_html=True)
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("<div class='card'>👥 Student Dashboard</div>", unsafe_allow_html=True)
        st.subheader("🧭 Navigation")
        student_menu = st.radio(
            "Select Section",
            ["My Assignments", "Performance", "Source Materials", "AI Tutor", "Learning Path"]
        )
        st.markdown("</div>", unsafe_allow_html=True)
        
        if st.button("Logout", key="student_logout_btn"):
            st.session_state.user_type = None
            st.session_state.logged_in_user_email = None  # Clear the logged in user's email
            save_session_state()  # Clear session state in MongoDB
            st.rerun()
    
    # My Assignments Section
    if student_menu == "My Assignments":
        show_student_assignments(current_student)
    
    # Performance Section
    elif student_menu == "Performance":
        show_student_performance(current_student)
    
    # Source Materials Section
    elif student_menu == "Source Materials":
        show_student_source_materials()
    
    # AI Tutor Section
    elif student_menu == "AI Tutor":
        show_ai_tutor(current_student)
    
    # Personalized Learning Path Section
    elif student_menu == "Learning Path":
        show_learning_path_generator(current_student)
    
    # Footer
    st.markdown("<div class='footer fade-in'><b>Sahayak+</b> - The AI That Reads Between the Lines<BR>Built by Team Sahayak+</div>", unsafe_allow_html=True)

def show_student_assignments(current_student):
    st.markdown("<div class='card fade-in'><b>👥 Department Of AI & ML</b></div>", unsafe_allow_html=True)
    st.subheader("📝 My Assignments")
    
    # Filter assignments for current student
    student_assignments = [a for a in st.session_state.assignments if a["student_id"] == current_student["id"]]
    
    # Further filter to only include valid assignments (not resources)
    filtered_assignments = []
    for assignment in student_assignments:
        if assignment["content_id"] <= len(st.session_state.generated_content):
            content = st.session_state.generated_content[assignment["content_id"]-1]
            # Only include assignments (content without answers), not resources (content with answers)
            # Flashcards are always resources
            if content["type"] in ["MCQ", "Worksheet"] and "Without Answers" in content["title"]:
                # Also exclude debug content
                if "debug" not in content["title"].lower():
                    filtered_assignments.append(assignment)
            # Classification can be assigned either way, but we'll treat it as assignment
            elif content["type"] == "Classification":
                if "debug" not in content["title"].lower():
                    filtered_assignments.append(assignment)
    
    student_assignments = filtered_assignments
    
    if student_assignments:
        # Convert assignments to DataFrame for better display
        df_assignments = pd.DataFrame(student_assignments)
        
        # Add content details
        df_assignments["content_title"] = df_assignments["content_id"].apply(
            lambda x: st.session_state.generated_content[x-1]["title"] if x <= len(st.session_state.generated_content) else "Unknown"
        )
        
        # Display assignments table
        st.dataframe(df_assignments[["id", "content_title", "assigned_date", "due_date", "status"]], 
                     use_container_width=True)
        
        # Assignment details and interaction
        st.markdown("### 📝 Assignment Details")
        selected_assignment_id = st.selectbox(
            "Select Assignment to View Details",
            df_assignments["id"].tolist()
        )
        
        if selected_assignment_id:
            assignment = next((a for a in student_assignments if a["id"] == selected_assignment_id), None)
            if assignment:
                content = st.session_state.generated_content[assignment["content_id"]-1] if assignment["content_id"] <= len(st.session_state.generated_content) else None
                
                if content:
                    st.markdown(f"**Assignment:** {content['title']}")
                    st.markdown(f"**Status:** {assignment['status']}")
                    st.markdown(f"**Due Date:** {assignment['due_date']}")
                    
                    # Display content (without answers for students)
                    st.markdown("### 📖 Assignment Content")
                    st.text_area("", content['content'], height=300, key=f"content_{assignment['id']}")
                    
                    # Check if there's a "With Answers" version available for reference
                    with_answers_content = None
                    for item in st.session_state.generated_content:
                        if (item["type"] == content["type"] and 
                            "With Answers" in item["title"] and
                            content["title"].replace("Without Answers", "With Answers") == item["title"]):
                            with_answers_content = item
                            break
                    
                    # Show reference materials if available
                    if with_answers_content:
                        with st.expander("📚 Reference Materials (Answer Key)", expanded=False):
                            st.markdown("### Answer Key")
                            st.text_area("Answer Key Content", with_answers_content['content'], height=300, key=f"answer_key_{assignment['id']}")
                            st.info("This answer key is provided for your reference. Please use it to check your understanding after completing the assignment.")
                    
                    # MCQ Quiz Section
                    if "MCQ" in content['type']:
                        st.markdown("### 🧠 MCQ Quiz")
                        
                        # Parse MCQ questions (without answers for student version)
                        questions = parse_mcqs_without_answers(content['content'])
                        
                        # Try to get answers from "With Answers" version if available
                        if with_answers_content:
                            answer_questions = parse_mcqs_with_answers(with_answers_content['content'])
                            # Merge questions with their correct answers
                            for i, q in enumerate(questions):
                                if i < len(answer_questions):
                                    q["correct_answer"] = answer_questions[i].get("correct_answer")
                        
                        # Inform student about auto-evaluation
                        if "Without Answers" in content['title']:
                            st.info("📝 Note: This quiz will be automatically evaluated by AI after submission.")
                        else:
                            st.info("📝 Note: This quiz has predefined answers and will be automatically evaluated.")
                        
                        if questions:
                            # Initialize student answers in session state
                            answers_key = f"quiz_answers_{assignment['id']}"
                            if answers_key not in st.session_state:
                                st.session_state[answers_key] = [""] * len(questions)
                            
                            # Display questions and collect answers
                            for i, question in enumerate(questions):
                                st.markdown(f"**Question {i+1}:** {question['question']}")
                                for j, option in enumerate(question['options']):
                                    st.markdown(option)
                                
                                # Student answer input
                                student_answer = st.selectbox(
                                    f"Select your answer for Question {i+1}",
                                    [""] + question['options'],
                                    key=f"q_{assignment['id']}_{i}"
                                )
                                
                                # Update session state
                                st.session_state[answers_key][i] = student_answer
                            
                            # Submit quiz button
                            if st.button("Submit Quiz", key=f"submit_quiz_{assignment['id']}"):
                                student_answers = st.session_state[answers_key]
                                
                                # Auto-evaluate if we have correct answers
                                if with_answers_content and all(q.get("correct_answer") for q in questions):
                                    # Auto-grade the quiz
                                    score, correct, total = evaluate_mcq_quiz(questions, student_answers)
                                    
                                    # Save quiz result to session state
                                    result_key = f"quiz_result_{assignment['id']}"
                                    st.session_state[result_key] = {
                                        "total": total,
                                        "correct": correct,
                                        "score": score,
                                        "submitted": True
                                    }
                                    
                                    # Update assignment status
                                    assignment["status"] = "Completed"
                                    
                                    # Save to MongoDB if available
                                    if MONGO_AVAILABLE and client:
                                        try:
                                            assignments_collection.update_one(
                                                {"id": assignment["id"]},
                                                {"$set": {"status": "Completed"}}
                                            )
                                            
                                            # Save quiz result
                                            quiz_result = {
                                                "assignment_id": assignment["id"],
                                                "student_id": current_student["id"],
                                                "answers": student_answers,
                                                "score": score,
                                                "correct": correct,
                                                "total": total,
                                                "submitted_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                            }
                                            quiz_results_collection.replace_one(
                                                {"assignment_id": assignment["id"], "student_id": current_student["id"]}, 
                                                quiz_result, 
                                                upsert=True
                                            )
                                        except Exception as e:
                                            st.warning(f"Could not save quiz result to MongoDB: {e}")
                                    
                                    st.success(f"Quiz submitted and auto-graded! Your score: {correct}/{total} ({score:.1f}%)")
                                    if score >= 80:
                                        st.success("Excellent work! 🎉")
                                    elif score >= 60:
                                        st.info("Good job! 👍")
                                    else:
                                        st.warning("Keep practicing! 💪")
                                    
                                    # Update performance metrics
                                    st.rerun()
                                else:
                                    # For MCQs without answers, we'll auto-grade using AI
                                    # Generate correct answers using AI
                                    with st.spinner("Auto-evaluating your quiz using AI..."):
                                        try:
                                            # Create a prompt to generate answers for the MCQs
                                            answer_generation_prompt = f"""
                                            You are an expert educator. Given the following MCQs without answers, please provide the correct answers for each question.
                                            
                                            MCQs:
                                            {content['content']}
                                            
                                            Please provide ONLY the correct answers in the format:
                                            1) a
                                            2) b
                                            3) c
                                            etc.
                                            """
                                            
                                            # Generate answers using Gemini
                                            answer_response = model.generate_content([answer_generation_prompt])
                                            ai_generated_answers = answer_response.text
                                            
                                            # Parse the AI-generated answers
                                            ai_answers = []
                                            for line in ai_generated_answers.split('\n'):
                                                line = line.strip()
                                                if line and ') ' in line:
                                                    answer = line.split(') ')[1].strip().lower()
                                                    ai_answers.append(answer)
                                            
                                            # Evaluate student answers against AI-generated answers
                                            correct_count = 0
                                            total_questions = len(questions)
                                            
                                            for i, (student_answer, ai_answer) in enumerate(zip(student_answers, ai_answers)):
                                                if student_answer and ai_answer:
                                                    # Extract the option letter from student answer
                                                    student_option = student_answer.split(')')[0].strip().lower() if ')' in student_answer else student_answer.strip().lower()
                                                    if student_option == ai_answer:
                                                        correct_count += 1
                                            
                                            score = (correct_count / total_questions * 100) if total_questions > 0 else 0
                                            
                                            # Save quiz result to session state
                                            result_key = f"quiz_result_{assignment['id']}"
                                            st.session_state[result_key] = {
                                                "total": total_questions,
                                                "correct": correct_count,
                                                "score": score,
                                                "submitted": True
                                            }
                                            
                                            # Update assignment status
                                            assignment["status"] = "Completed"
                                            
                                            # Save to MongoDB if available
                                            if MONGO_AVAILABLE and client:
                                                try:
                                                    if assignments_collection:
                                                        assignments_collection.update_one(
                                                            {"id": assignment["id"]},
                                                            {"$set": {"status": "Completed"}}
                                                        )
                                                        
                                                        # Save quiz result
                                                        quiz_result = {
                                                            "assignment_id": assignment["id"],
                                                            "student_id": current_student["id"],
                                                            "answers": student_answers,
                                                            "ai_generated_answers": ai_answers,
                                                            "score": score,
                                                            "correct": correct_count,
                                                            "total": total_questions,
                                                            "submitted_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                                        }
                                                        if quiz_results_collection:
                                                            quiz_results_collection.replace_one(
                                                                {"assignment_id": assignment["id"], "student_id": current_student["id"]}, 
                                                                quiz_result, 
                                                                upsert=True
                                                            )
                                                except Exception as e:
                                                    st.warning(f"Could not save quiz result to MongoDB: {e}")
                                            
                                            st.success(f"Quiz submitted and auto-graded by AI! Your score: {correct_count}/{total_questions} ({score:.1f}%)")
                                            if score >= 80:
                                                st.success("Excellent work! 🎉")
                                            elif score >= 60:
                                                st.info("Good job! 👍")
                                            else:
                                                st.warning("Keep practicing! 💪")
                                            
                                            # Update performance metrics
                                            st.rerun()
                                        except Exception as e:
                                            st.error(f"Error during AI auto-evaluation: {e}")
                                            # Fallback to manual evaluation if AI fails
                                            
                                            # Save quiz result to session state
                                            result_key = f"quiz_result_{assignment['id']}"
                                            st.session_state[result_key] = {
                                                "total": len(questions),
                                                "correct": 0,  # Will be set by teacher
                                                "score": 0,    # Will be set by teacher
                                                "submitted": True
                                            }
                                            
                                            # Update assignment status
                                            assignment["status"] = "Completed"
                                            
                                            # Save to MongoDB if available
                                            if MONGO_AVAILABLE and client:
                                                try:
                                                    if assignments_collection:
                                                        assignments_collection.update_one(
                                                            {"id": assignment["id"]},
                                                            {"$set": {"status": "Completed"}}
                                                        )
                                                        
                                                        # Save quiz submission
                                                        quiz_submission = {
                                                            "assignment_id": assignment["id"],
                                                            "student_id": current_student["id"],
                                                            "answers": student_answers,
                                                            "submitted_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                                        }
                                                        if quiz_results_collection:
                                                            quiz_results_collection.replace_one(
                                                                {"assignment_id": assignment["id"], "student_id": current_student["id"]}, 
                                                                quiz_submission, 
                                                                upsert=True
                                                            )
                                                except Exception as e:
                                                    st.warning(f"Could not save quiz submission to MongoDB: {e}")
                                            
                                            st.success("Quiz submitted successfully! This quiz has been auto-evaluated by AI.")
                                            st.rerun()
                        else:
                            st.warning("Could not parse MCQ questions. Please contact your teacher.")
                    
                    # Worksheet Section
                    elif "Worksheet" in content['type']:
                        st.markdown("### 📝 Worksheet")
                        
                        # Check if this is a worksheet with or without answers
                        if "Without Answers" in content['title']:
                            st.info("This worksheet was generated without answers. Please submit your answers as a PDF file for manual evaluation by your teacher.")
                            
                            # File uploader for PDF submission
                            uploaded_file = st.file_uploader("Upload your completed worksheet as a PDF", type=["pdf"], key=f"worksheet_upload_{assignment['id']}")
                            
                            if st.button("Submit Worksheet as PDF", key=f"submit_worksheet_pdf_{assignment['id']}"):
                                if uploaded_file is not None:
                                    # Save file info to session state
                                    submission_key = f"worksheet_submission_{assignment['id']}"
                                    st.session_state[submission_key] = {
                                        "file_name": uploaded_file.name,
                                        "file_size": uploaded_file.size,
                                        "submitted": True,
                                        "submitted_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                    }
                                    
                                    # Update assignment status
                                    assignment["status"] = "Completed"
                                    
                                    # Save to MongoDB if available
                                    if MONGO_AVAILABLE and client:
                                        try:
                                            if assignments_collection:
                                                assignments_collection.update_one(
                                                    {"id": assignment["id"]},
                                                    {"$set": {"status": "Completed"}}
                                                )
                                            
                                            # Save worksheet submission info
                                            worksheet_submission = {
                                                "assignment_id": assignment["id"],
                                                "student_id": current_student["id"],
                                                "file_name": uploaded_file.name,
                                                "file_size": uploaded_file.size,
                                                "submitted_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                            }
                                            if worksheet_submissions_collection:
                                                worksheet_submissions_collection.replace_one(
                                                    {"assignment_id": assignment["id"], "student_id": current_student["id"]}, 
                                                    worksheet_submission, 
                                                    upsert=True
                                                )
                                        except Exception as e:
                                            st.warning(f"Could not save worksheet submission to MongoDB: {e}")
                                    
                                    st.success("Worksheet PDF submitted successfully! Your teacher will evaluate it manually.")
                                    st.rerun()
                                else:
                                    st.warning("Please upload your completed worksheet as a PDF file.")
                        else:
                            # Worksheet with answers - text submission
                            # Initialize worksheet answers in session state
                            submission_key = f"worksheet_submission_{assignment['id']}"
                            if submission_key not in st.session_state:
                                st.session_state[submission_key] = {
                                    "answers": "",
                                    "submitted": False
                                }
                            
                            # Get current submission data
                            submission = st.session_state[submission_key]
                            
                            # Worksheet answers input
                            worksheet_answers = st.text_area(
                                "Enter your answers:",
                                value=submission["answers"],
                                height=300,
                                key=f"worksheet_answers_{assignment['id']}"
                            )
                            
                            # Save draft button
                            if st.button("Save Draft", key=f"save_draft_{assignment['id']}"):
                                st.session_state[submission_key] = {
                                    "answers": worksheet_answers,
                                    "submitted": False
                                }
                                st.success("Worksheet draft saved!")
                            
                            # Submit worksheet button
                            if st.button("Submit Worksheet", key=f"submit_worksheet_{assignment['id']}"):
                                if worksheet_answers.strip():
                                    st.session_state[submission_key] = {
                                        "answers": worksheet_answers,
                                        "submitted": True,
                                        "submitted_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                    }
                                    
                                    # Update assignment status
                                    assignment["status"] = "Completed"
                                    
                                    # Save to MongoDB if available
                                    if MONGO_AVAILABLE and client:
                                        try:
                                            if assignments_collection:
                                                assignments_collection.update_one(
                                                    {"id": assignment["id"]},
                                                    {"$set": {"status": "Completed"}}
                                                )
                                            
                                            # Save worksheet submission
                                            worksheet_submission = {
                                                "assignment_id": assignment["id"],
                                                "student_id": current_student["id"],
                                                "answers": worksheet_answers,
                                                "submitted_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                            }
                                            if worksheet_submissions_collection:
                                                worksheet_submissions_collection.replace_one(
                                                    {"assignment_id": assignment["id"], "student_id": current_student["id"]}, 
                                                    worksheet_submission, 
                                                    upsert=True
                                                )
                                        except Exception as e:
                                            st.warning(f"Could not save worksheet submission to MongoDB: {e}")
                                    
                                    st.success("Worksheet submitted successfully!")
                                    st.rerun()
                                else:
                                    st.warning("Please enter your answers before submitting.")
    else:
        st.info("No assignments available at the moment.")

def show_student_performance(current_student):
    st.markdown("<div class='card fade-in'></div>", unsafe_allow_html=True)
    st.subheader("📈 My Performance")
    
    # Filter assignments for current student
    student_assignments = [a for a in st.session_state.assignments if a["student_id"] == current_student["id"]]
    
    # Calculate completion statistics for this student
    total_assignments = len(student_assignments)
    completed_assignments = len([a for a in student_assignments if a["status"] == "Completed"])
    
    if total_assignments > 0:
        completion_rate = (completed_assignments / total_assignments) * 100
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Assignments", total_assignments)
        
        with col2:
            st.metric("Completed", completed_assignments)
        
        with col3:
            st.metric("Completion Rate", f"{completion_rate:.1f}%")
        
        # Progress bar
        st.progress(completion_rate / 100)
        
        # Performance analysis
        st.markdown("### 📊 Performance Analysis")
        
        # Calculate performance based on different content types
        mcq_assignments = [a for a in student_assignments if "MCQ" in st.session_state.generated_content[a["content_id"]-1]["type"]]
        worksheet_assignments = [a for a in student_assignments if "Worksheet" in st.session_state.generated_content[a["content_id"]-1]["type"]]
        other_assignments = [a for a in student_assignments if a not in mcq_assignments and a not in worksheet_assignments]
        
        mcq_completed = len([a for a in mcq_assignments if a["status"] == "Completed"])
        worksheet_completed = len([a for a in worksheet_assignments if a["status"] == "Completed"])
        other_completed = len([a for a in other_assignments if a["status"] == "Completed"])
        
        # Display performance by content type
        performance_data = {
            "Assignment Type": ["MCQs", "Worksheets", "Other"],
            "Total": [len(mcq_assignments), len(worksheet_assignments), len(other_assignments)],
            "Completed": [mcq_completed, worksheet_completed, other_completed]
        }
        
        performance_df = pd.DataFrame(performance_data)
        # Calculate completion rates
        performance_df["Completion Rate"] = performance_df.apply(
            lambda row: f"{row['Completed']}/{row['Total']} ({(row['Completed']/row['Total']*100):.1f}%)" if row['Total'] > 0 else "0/0 (0%)", 
            axis=1
        )
        
        st.dataframe(performance_df[["Assignment Type", "Completion Rate"]], use_container_width=True)
        
        # Overall performance score
        if total_assignments > 0:
            performance_score = (completed_assignments / total_assignments) * 100
            st.markdown(f"### 🏆 Overall Performance Score: {performance_score:.1f}%")
            
            # Performance feedback
            if performance_score >= 90:
                st.success("Excellent work! Keep up the great performance!")
            elif performance_score >= 75:
                st.info("Good job! You're doing well.")
            elif performance_score >= 50:
                st.warning("You're making progress. Try to complete more assignments.")
            else:
                st.error("You need to focus more on completing your assignments.")
    else:
        st.info("No progress data available yet. Complete some assignments to see your progress.")
    
    st.markdown("</div>", unsafe_allow_html=True)

def show_student_source_materials():
    st.markdown("<div class='card fade-in'><b>👥 Department Of AI & ML</b></div>", unsafe_allow_html=True)
    st.subheader("📚 Learning Resources")
    
    # Tabs for different resource types
    resource_tab1, resource_tab2, resource_tab3 = st.tabs(["📝 MCQs and Worksheets", "📖 Textbooks", "🃏 Flashcards"])
    
    with resource_tab1:
        st.markdown("### Learning Resources (With Answers)")
        
        # Find all content with "With Answers" in the title (these are resources, not assignments)
        resources = [content for content in st.session_state.generated_content 
                   if ("With Answers" in content["title"]) or 
                      (content["type"] == "Flashcard") or 
                      (content["type"] == "Classification")]
        
        if resources:
            for content in resources:
                with st.expander(f"📝 {content['title']} ({content['type']})", expanded=False):
                    st.markdown(f"**Type:** {content['type']}")
                    st.markdown(f"**Created on:** {content['created_date']}")
                    st.markdown("### Content:")
                    st.text_area("", content['content'], height=300, key=f"resource_{content['id']}")
                    
                    # Add download button for all resources
                    filename = f"{content['title'].replace(' ', '_')}_{content['type']}.txt"
                    st.download_button(
                        "⬇ Download Resource",
                        content['content'],
                        filename,
                        key=f"download_resource_{content['id']}"
                    )
        else:
            st.info("No learning resources available yet. Your teacher will generate them soon.")
    
    with resource_tab2:
        st.markdown("### Uploaded PDF Files")
        
        if st.session_state.uploaded_pdfs:
            for pdf in st.session_state.uploaded_pdfs:
                with st.expander(f"📄 {pdf['filename']} (Uploaded: {pdf['upload_date']})", expanded=False):
                    st.markdown(f"**Filename:** {pdf['filename']}")
                    st.markdown(f"**Upload Date:** {pdf['upload_date']}")
                    
                    # Display PDF using base64 encoded data
                    try:
                        import base64
                        pdf_display = f'<iframe src="data:application/pdf;base64,{pdf["file_data"]}" width="100%" height="600px"></iframe>'
                        st.markdown(pdf_display, unsafe_allow_html=True)
                    except Exception as e:
                        st.warning(f"Could not display PDF: {e}")
        else:
            st.info("No PDF files have been uploaded yet.")
    
    with resource_tab3:
        st.markdown("### Flashcards")
        
        # Find all flashcard content
        flashcards = [content for content in st.session_state.generated_content if content["type"] == "Flashcard"]
        
        if flashcards:
            for content in flashcards:
                st.markdown(f"#### {content['title']}")
                st.markdown(f"**Created on:** {content['created_date']}")
                
                # Parse flashcard content
                flashcard_lines = content['content'].split('\n')
                flashcard_pairs = []
                current_question = ""
                current_answer = ""
                
                for line in flashcard_lines:
                    line = line.strip()
                    if line.startswith("**Question:**"):
                        if current_question and current_answer:
                            flashcard_pairs.append((current_question, current_answer))
                        current_question = line.replace("**Question:**", "").strip()
                        current_answer = ""
                    elif line.startswith("**Answer:**"):
                        current_answer = line.replace("**Answer:**", "").strip()
                
                # Add the last pair if exists
                if current_question and current_answer:
                    flashcard_pairs.append((current_question, current_answer))
                
                # Display flashcards as individual interactive cards
                if flashcard_pairs:
                    # Initialize session state for flashcard flipping
                    for i in range(len(flashcard_pairs)):
                        flip_key = f"flip_card_{content['id']}_{i}"
                        if flip_key not in st.session_state:
                            st.session_state[flip_key] = False
                    
                    # Display flashcards in a grid
                    cols = st.columns(2)
                    for i, (question, answer) in enumerate(flashcard_pairs):
                        with cols[i % 2]:
                            st.markdown(f"**Card {i+1}**")
                            
                            # Flip button key
                            flip_key = f"flip_card_{content['id']}_{i}"
                            
                            # Display question or answer based on flip state
                            if not st.session_state[flip_key]:
                                # Question side
                                st.markdown(f"""
                                <div style="border: 2px solid #4CAF50; border-radius: 10px; padding: 15px; margin: 10px 0; background-color: #e8f5e9;">
                                    <p style="font-size: 16px; margin: 0;"><strong>Q:</strong> {question}</p>
                                </div>
                                """, unsafe_allow_html=True)
                            else:
                                # Answer side
                                st.markdown(f"""
                                <div style="border: 2px solid #2196F3; border-radius: 10px; padding: 15px; margin: 10px 0; background-color: #e3f2fd;">
                                    <p style="font-size: 16px; margin: 0;"><strong>A:</strong> {answer}</p>
                                </div>
                                """, unsafe_allow_html=True)
                            
                            # Flip button
                            if st.button("🔄 Flip", key=f"flip_btn_{content['id']}_{i}"):
                                st.session_state[flip_key] = not st.session_state[flip_key]
                                st.rerun()
                            
                            st.markdown("---")
                else:
                    st.info("No flashcards available in the correct format.")
        else:
            st.info("No flashcards available yet. Your teacher will generate them soon.")
    
    st.markdown("</div>", unsafe_allow_html=True)

# ------------------------------------------------------
# AI TUTOR FOR STUDENTS
# ------------------------------------------------------
def show_ai_tutor(current_student):
    st.markdown("<div class='card fade-in'><b>👥 Department Of AI & ML</b></div>", unsafe_allow_html=True)
    st.subheader("🤖 AI Tutor")
    st.markdown("""
    Welcome to your personal AI tutor! Ask any questions related to your studies and get instant help.
    The AI tutor can assist with explanations, problem solving, and concept clarification.
    """, unsafe_allow_html=True)
    
    # Initialize chat history
    if "ai_tutor_messages" not in st.session_state:
        st.session_state.ai_tutor_messages = []
    
    # Display chat messages from history on app rerun
    for message in st.session_state.ai_tutor_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Accept user input
    if prompt := st.chat_input("Ask your question here..."):
        # Add user message to chat history
        st.session_state.ai_tutor_messages.append({"role": "user", "content": prompt})
        
        # Display user message in chat message container
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Display assistant response in chat message container
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            
            # Create a prompt for the AI tutor
            tutor_prompt = f"""
            You are an AI tutor helping a student with their studies. 
            The student has asked the following question: "{prompt}"
            
            Please provide a clear, helpful, and educational response.
            Make sure your answer is easy to understand and directly addresses the student's question.
            If the question is unclear, ask for clarification.
            If it's about a specific subject, provide relevant examples.
            Keep your response focused and educational.
            """
            
            try:
                # Generate response using the existing model
                response = model.generate_content([tutor_prompt])
                full_response = response.text
                
                # Simulate typing effect
                displayed_response = ""
                for chunk in full_response.split():
                    displayed_response += chunk + " "
                    message_placeholder.markdown(displayed_response + "▌")
                
                message_placeholder.markdown(full_response)
            except Exception as e:
                full_response = "Sorry, I encountered an error while processing your question. Please try again."
                message_placeholder.markdown(full_response)
        
        # Add assistant response to chat history
        st.session_state.ai_tutor_messages.append({"role": "assistant", "content": full_response})
    
    st.markdown("</div>", unsafe_allow_html=True)

# ------------------------------------------------------
# PERSONALIZED LEARNING PATH GENERATOR
# ------------------------------------------------------
def show_learning_path_generator(current_student):
    st.markdown("<div class='card fade-in'><b>👥 Department Of AI & ML</b></div>", unsafe_allow_html=True)
    st.subheader("🎯 Personalized Learning Path")
    st.markdown("""
    Create your personalized learning path to master any topic. Our AI will generate a customized study plan 
    based on your goals, current level, and learning preferences.
    """, unsafe_allow_html=True)
    
    # Initialize session state for learning paths
    if "learning_paths" not in st.session_state:
        st.session_state.learning_paths = {}
    
    # Input form for learning path generation
    with st.form("learning_path_form"):
        st.markdown("### 🎯 Learning Goals")
        topic = st.text_input("What topic would you like to master?", placeholder="e.g., Algebra, History of Rome, Photosynthesis")
        
        col1, col2 = st.columns(2)
        with col1:
            current_level = st.select_slider(
                "Current Knowledge Level",
                options=["Beginner", "Elementary", "Intermediate", "Advanced", "Expert"],
                value="Beginner"
            )
        with col2:
            target_level = st.select_slider(
                "Target Knowledge Level",
                options=["Beginner", "Elementary", "Intermediate", "Advanced", "Expert"],
                value="Intermediate"
            )
        
        st.markdown("### ⏱️ Study Preferences")
        study_duration = st.slider("How many weeks do you have to master this topic?", 1, 24, 4)
        
        study_time = st.radio(
            "How much time can you dedicate daily?",
            ["15-30 minutes", "30-60 minutes", "1-2 hours", "2+ hours"]
        )
        
        learning_style = st.multiselect(
            "Preferred Learning Methods (select all that apply)",
            ["Visual (diagrams, videos)", "Reading/Writing", "Hands-on Practice", "Discussion/Teaching Others", "Quizzes/Tests"],
            ["Reading/Writing", "Quizzes/Tests"]
        )
        
        # Submit button
        submitted = st.form_submit_button("Generate My Learning Path")
    
    # Generate learning path when form is submitted
    if submitted and topic:
        with st.spinner("Generating your personalized learning path..."):
            try:
                # Create a prompt for the AI to generate a learning path
                learning_path_prompt = f"""
                You are an expert educational advisor creating personalized learning paths for students.
                
                Student Profile:
                - Name: {current_student['name']}
                - Topic to Master: {topic}
                - Current Level: {current_level}
                - Target Level: {target_level}
                - Time Available: {study_duration} weeks
                - Daily Study Time: {study_time}
                - Preferred Learning Styles: {', '.join(learning_style) if learning_style else 'Not specified'}
                
                Please create a detailed, week-by-week learning path that includes:
                1. Weekly objectives and milestones
                2. Specific learning activities for each week
                3. Simple and implementable learning strategies
                4. Recommended resources (if applicable)
                5. Self-assessment checkpoints
                6. Tips for overcoming common challenges
                
                Format the response in a clear, structured way with:
                - Week numbers as headings
                - Bullet points for activities and strategies
                - Clear progression from beginner to advanced concepts
                
                Make the learning path practical, achievable, and tailored to the student's profile.
                """
                
                # Generate response using the existing model
                response = model.generate_content([learning_path_prompt])
                learning_path = response.text
                
                # Store the learning path in session state
                path_key = f"{topic}_{current_level}_to_{target_level}"
                st.session_state.learning_paths[path_key] = {
                    "topic": topic,
                    "current_level": current_level,
                    "target_level": target_level,
                    "duration": study_duration,
                    "content": learning_path,
                    "generated_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                
                # Display the generated learning path
                st.success("✅ Your personalized learning path has been generated!")
                st.markdown(f"## 📚 Learning Path for {topic}")
                st.markdown(f"**Duration:** {study_duration} weeks | **Level:** {current_level} → {target_level}")
                st.markdown("---")
                st.markdown(learning_path)
                
            except Exception as e:
                st.error("Sorry, I encountered an error while generating your learning path. Please try again.")
                print(f"Error generating learning path: {e}")
    
    # Display previously generated learning paths
    if st.session_state.learning_paths:
        st.markdown("### 📖 Your Saved Learning Paths")
        path_options = list(st.session_state.learning_paths.keys())
        selected_path_key = st.selectbox("Select a learning path to review", path_options)
        
        if selected_path_key and selected_path_key in st.session_state.learning_paths:
            path_data = st.session_state.learning_paths[selected_path_key]
            st.markdown(f"## 📚 {path_data['topic']} Learning Path")
            st.markdown(f"**Generated on:** {path_data['generated_date']}")
            st.markdown(f"**Duration:** {path_data['duration']} weeks | **Level:** {path_data['current_level']} → {path_data['target_level']}")
            st.markdown("---")
            st.markdown(path_data['content'])
    
    st.markdown("</div>", unsafe_allow_html=True)

# ------------------------------------------------------
# MAIN APPLICATION
# ------------------------------------------------------
def main():
    if st.session_state.user_type is None:
        show_login_page()
    elif st.session_state.user_type == "Teacher":
        show_teacher_dashboard()
    elif st.session_state.user_type == "Student":
        show_student_dashboard()

if __name__ == "__main__":
    main()

