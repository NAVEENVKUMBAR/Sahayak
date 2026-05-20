# Sahayak Application Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        A[Web Browser] --> B[Streamlit UI]
    end
    
    subgraph "Application Layer"
        B --> C[Main Application enhanced_app.py]
        
        C --> D[Authentication Module]
        C --> E[Teacher Dashboard]
        C --> F[Student Dashboard]
        C --> G[Content Generation]
        C --> H[Assignment Management]
        C --> I[Data Management]
        
        E --> J[Student Assignments]
        E --> K[Resource Access]
        E --> L[Performance Tracking]
        
        F --> M[Profile Management]
        F --> N[Student Management]
        F --> O[Content Creation]
        F --> P[Assignment Distribution]
        F --> Q[Analytics Module]
    end
    
    subgraph "AI Services"
        G --> R[Gemini AI API]
        R --> S[Content Classification]
        R --> T[MCQ Generation]
        R --> U[Worksheet Generation]
        R --> V[Flashcard Generation]
    end
    
    subgraph "Data Processing"
        G --> W[PDF Text Extraction]
        W --> X[PyMuPDF]
        W --> Y[Pytesseract OCR]
    end
    
    subgraph "Data Layer"
        C --> Z[MongoDB Database]
        Z --> AA[Users Collection]
        Z --> AB[Students Collection]
        Z --> AC[Generated Content]
        Z --> AD[Assignments]
        Z --> AE[Quiz Results]
        Z --> AF[Worksheet Submissions]
        Z --> AG[Worksheet Evaluations]
        Z --> AH[Processed Textbooks]
        Z --> AI[Teacher Profiles]
        Z --> AJ[Uploaded PDFs]
    end
    
    subgraph "External Services"
        R --> AK[Google AI Services]
        X --> AL[PDF Processing Libraries]
        Y --> AM[OCR Libraries]
    end
    
    style A fill:#e1f5fe
    style B fill:#b3e5fc
    style C fill:#81d4fa
    style R fill:#ffcc80
    style Z fill:#c8e6c9
    style AK fill:#ffcdd2
    style AL fill:#f8bbd0
    style AM fill:#f8bbd0
    
    classDef frontend fill:#e1f5fe,stroke:#333;
    classDef app fill:#b3e5fc,stroke:#333;
    classDef ai fill:#ffcc80,stroke:#333;
    classDef data fill:#c8e6c9,stroke:#333;
    classDef external fill:#ffcdd2,stroke:#333;
    
    class A,B frontend
    class C,D,E,F,G,H,I,J,K,L,M,N,O,P,Q app
    class R,S,T,U,V ai
    class Z,AA,AB,AC,AD,AE,AF,AG,AH,AI,AJ data
    class AK,AL,AM external
```