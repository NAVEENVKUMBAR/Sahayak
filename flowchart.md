# Sahayak Application Flowchart

```mermaid
graph TD
    A[Start] --> B[Login Page]
    B --> C{User Type?}
    C -->|Teacher| D[Teacher Dashboard]
    C -->|Student| E[Student Dashboard]
    
    D --> F[Profile Setup]
    F --> G[Student Management]
    G --> H[Add Students]
    H --> I[Auto-generate Credentials]
    
    D --> J[Content Generation]
    J --> K[Upload PDF]
    K --> L[Extract Text]
    L --> M[AI Content Generation]
    M --> N[Classification]
    M --> O[MCQ Generation]
    M --> P[Worksheet Generation]
    M --> Q[Flashcard Generation]
    
    D --> R[Assignment Management]
    R --> S[Select Content]
    R --> T[Select Student]
    R --> U[Assign Content]
    
    D --> V[Analytics]
    V --> W[View Student Progress]
    V --> X[View Assignment Stats]
    
    E --> Y[My Assignments]
    Y --> Z[View Assigned Content]
    Z --> AA[MCQ Quiz]
    Z --> AB[Worksheet]
    
    E --> AC[Resources]
    AC --> AD[Answer Keys]
    AC --> AE[Textbooks]
    AC --> AF[Flashcards]
    
    E --> AG[Performance]
    AG --> AH[View Progress]
    AG --> AI[View Scores]
    
    subgraph Teacher_Flow
        D --> F
        F --> G
        G --> J
        J --> R
        R --> V
    end
    
    subgraph Student_Flow
        E --> Y
        Y --> AC
        AC --> AG
    end
    
    subgraph Content_Generation
        J --> K
        K --> M
        M --> N
        M --> O
        M --> P
        M --> Q
    end
    
    subgraph Student_Interaction
        Z --> AA
        Z --> AB
        AA --> AJ[Submit Quiz]
        AB --> AK[Submit Worksheet]
    end
    
    AJ --> AL[Auto-grade if Answers Available]
    AL --> AM[Save Results]
    AK --> AN[Save Submission]
    
    subgraph Resource_Access
        AC --> AD
        AC --> AE
        AC --> AF
    end
```