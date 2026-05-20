# Sahayak Component Architecture

```mermaid
graph TB
    subgraph "User Interface Layer"
        A[Streamlit Web UI]
    end
    
    subgraph "Core Application Layer"
        B[Main Application]
        C[Authentication System]
        D[Session Management]
    end
    
    subgraph "Teacher Modules"
        E[Profile Management]
        F[Student Management]
        G[Content Generator]
        H[Assignment Manager]
        I[Analytics Engine]
    end
    
    subgraph "Student Modules"
        J[Assignment Interface]
        K[Quiz Engine]
        L[Worksheet Handler]
        M[Resource Center]
        N[Performance Dashboard]
    end
    
    subgraph "Content Processing"
        O[PDF Processor]
        P[Text Extractor]
        Q[AI Content Generator]
    end
    
    subgraph "Data Management"
        R[Database Interface]
        S[MongoDB Connector]
    end
    
    subgraph "External Services"
        T[Gemini AI API]
        U[MongoDB Database]
    end
    
    subgraph "Data Models"
        V[User Model]
        W[Student Model]
        X[Content Model]
        Y[Assignment Model]
        Z[Performance Model]
    end
    
    %% Connections
    A --> B
    B --> C
    B --> D
    B --> E
    B --> F
    B --> G
    B --> H
    B --> I
    B --> J
    B --> K
    B --> L
    B --> M
    B --> N
    B --> R
    
    E --> R
    F --> R
    G --> O
    G --> P
    G --> Q
    H --> R
    I --> R
    
    J --> R
    K --> R
    L --> R
    M --> R
    N --> R
    
    O --> P
    P --> Q
    Q --> T
    
    R --> S
    S --> U
    
    R --> V
    R --> W
    R --> X
    R --> Y
    R --> Z
    
    style A fill:#e3f2fd
    style B fill:#bbdefb
    style C fill:#90caf9
    style D fill:#90caf9
    style E fill:#f3e5f5
    style F fill:#f3e5f5
    style G fill:#f3e5f5
    style H fill:#f3e5f5
    style I fill:#f3e5f5
    style J fill:#e8f5e8
    style K fill:#e8f5e8
    style L fill:#e8f5e8
    style M fill:#e8f5e8
    style N fill:#e8f5e8
    style O fill:#fff3e0
    style P fill:#fff3e0
    style Q fill:#fff3e0
    style R fill:#fce4ec
    style S fill:#fce4ec
    style T fill:#ffebee
    style U fill:#ffebee
    style V fill:#fafafa
    style W fill:#fafafa
    style X fill:#fafafa
    style Y fill:#fafafa
    style Z fill:#fafafa
```