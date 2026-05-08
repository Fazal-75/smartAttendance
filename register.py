import cv2
import os
import numpy as np

import database



def get_camera():
    # Try different camera indices and backends (MSMF is native to Windows 10/11)
    for index in [0, 1, 2]:
        for backend in [cv2.CAP_MSMF, cv2.CAP_DSHOW, cv2.CAP_ANY]:
            cap = cv2.VideoCapture(index, backend)
            if cap is not None and cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    return cap
            if cap is not None:
                cap.release()
    return None

def register_teacher():
    print("\n--- Teacher Registration ---")
    name = input("Enter Teacher Name: ").strip()
    subject = input("Enter Subject/Course Name: ").strip()
    
    if name and subject:
        database.save_teacher(name, subject)
        print(f"[+] Success! Teacher {name} registered for {subject}.")
    else:
        print("[-] Error: Name and Subject cannot be empty.")

def register_student():
    print("\n--- Student Registration ---")
    roll_no = input("Enter Student Roll No.: ").strip()
    name = input("Enter Student Name: ").strip()
    
    if not roll_no or not name:
        print("[-] Error: Roll No. and Name cannot be empty.")
        return

    # 1. Get an internal ID linked to this roll_no and name
    internal_id = database.save_student(roll_no, name)

    # 2. Start the camera to capture multiple face samples
    cam = get_camera()
    if cam is None:
        print("[-] Error: Could not open any camera. Please check your webcam connection.")
        return
        
    cam.set(3, 640) # set video width
    cam.set(4, 480) # set video height

    # Load Haar cascade for face detection
    face_detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    print("\n[*] Look at the camera and wait... Capturing 30 frames for the new face recognition system.")
    
    if not os.path.exists('dataset'):
        os.makedirs('dataset')
        
    count = 0
    while True:
        ret, img = cam.read()
        if not ret:
            print("[-] Failed to grab frame.")
            break
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_detector.detectMultiScale(gray, 1.3, 5)

        for (x,y,w,h) in faces:
            cv2.rectangle(img, (x,y), (x+w,y+h), (255,0,0), 2)     
            count += 1
            # Save the captured face image into the dataset folder
            # format: dataset/User.[internalID].[Count].jpg
            cv2.imwrite(f"dataset/User.{internal_id}.{count}.jpg", gray[y:y+h,x:x+w])
            cv2.imshow('Capturing Faces', img)

        # wait 100ms between frames
        k = cv2.waitKey(100) & 0xff 
        if k == 27: # Press 'ESC' to stop early
            break
        elif count >= 30: # Max 30 samples 
             break

    cam.release()
    cv2.destroyAllWindows()
    
    print("\n[*] Training the face recognition model with the new data... Please wait.")
    train_model()
    print(f"\n[+] Registration successful for {name} ({roll_no}).")

def train_model():
    path = 'dataset'
    if not os.path.exists(path) or not os.listdir(path):
        return
        
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    imagePaths = [os.path.join(path,f) for f in os.listdir(path) if f.endswith('.jpg')]
    
    faceSamples=[]
    ids = []

    for imagePath in imagePaths:
        # Read image and convert to grayscale using opencv directly
        img_numpy = cv2.imread(imagePath, cv2.IMREAD_GRAYSCALE)
        
        # filename is "User.[id].[sample].jpg"
        id = int(os.path.split(imagePath)[-1].split(".")[1])
        
        # Images are already saved as cropped faces, so append them directly
        faceSamples.append(img_numpy)
        ids.append(id)

    if len(faceSamples) > 0:
        recognizer.train(faceSamples, np.array(ids))
        if not os.path.exists('trainer'):
            os.makedirs('trainer')
        recognizer.write('trainer/trainer.yml')
