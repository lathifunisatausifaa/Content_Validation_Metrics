# OCR Content Validation System

## Overview

This is a full-stack web application for validating extracted content against OCR-processed text. The system allows users to upload source files (PDFs, DOCX) and extracted content (JSON), then compares them using OCR technology to provide detailed validation metrics and recommendations.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: React with TypeScript
- **Build Tool**: Vite for fast development and building
- **Styling**: Tailwind CSS with shadcn/ui component library
- **State Management**: TanStack Query for server state management
- **Routing**: Wouter for lightweight client-side routing
- **UI Components**: Radix UI primitives with custom styling

### Backend Architecture
- **Runtime**: Node.js with Express.js
- **Language**: TypeScript with ES modules
- **File Processing**: Python scripts for OCR validation
- **File Upload**: Multer for handling multipart form data
- **Storage**: In-memory storage with interface for future database integration

### Data Storage Solutions
- **Current**: In-memory storage using Maps for development
- **Database Ready**: Drizzle ORM configured for PostgreSQL with Neon Database
- **File Storage**: Local file system for uploaded files

## Key Components

### Frontend Components
1. **File Upload Component**: Drag-and-drop file upload with validation
2. **Validation Metrics**: Visual display of validation scores and metrics
3. **Detailed Results**: Comprehensive analysis of missing/extra content
4. **Processing Status**: Real-time progress tracking with step indicators

### Backend Services
1. **OCR Validator**: Python service for content extraction and comparison
2. **Content Extractor**: Utility for processing various file formats
3. **Storage Interface**: Abstraction layer for data persistence
4. **File Processing**: Async processing of uploaded files

### Shared Schema
- **Validation Result**: Complete structure for validation outcomes
- **Process Status**: Progress tracking and status updates
- **Upload Request**: File upload validation schema

## Data Flow

1. **File Upload**: Users upload source and extract files via drag-and-drop interface
2. **Validation Processing**: 
   - Files are stored temporarily on server
   - Python OCR validator processes the files
   - Progress updates are sent to frontend via polling
3. **Results Display**: Comprehensive metrics and recommendations are displayed
4. **Report Generation**: Detailed JSON reports can be downloaded

## External Dependencies

### Frontend Dependencies
- **UI Framework**: React ecosystem with shadcn/ui components
- **Styling**: Tailwind CSS with PostCSS processing
- **Icons**: Lucide React icons
- **Date Handling**: date-fns for date formatting
- **HTTP Client**: Native fetch API with TanStack Query

### Backend Dependencies
- **Python Libraries**: 
  - PyMuPDF (fitz) for PDF processing
  - pytesseract for OCR functionality
  - PIL for image processing
  - python-docx for Word document processing
- **Node.js Libraries**:
  - Express.js for web server
  - Multer for file uploads
  - Drizzle ORM for database operations
  - Zod for schema validation

### Database Integration
- **ORM**: Drizzle with PostgreSQL dialect
- **Provider**: Neon Database (serverless PostgreSQL)
- **Migrations**: Automated schema management

## Deployment Strategy

### Development
- **Frontend**: Vite dev server with HMR
- **Backend**: tsx for TypeScript execution
- **Database**: Environment-based configuration

### Production
- **Build Process**: 
  - Frontend: Vite build to static assets
  - Backend: esbuild for Node.js bundle
- **File Structure**: Monorepo with shared TypeScript configuration
- **Environment**: Replit-optimized with development banners

### File Structure
```
├── client/           # React frontend
├── server/           # Express backend
├── shared/           # Shared TypeScript schemas
├── migrations/       # Database migrations
└── attached_assets/  # OCR validation scripts
```

The system is designed as a monorepo with clear separation between frontend, backend, and shared code, making it easy to maintain and deploy across different environments.