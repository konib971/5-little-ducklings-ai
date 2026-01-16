# Product Requirements Document (PRD): VideoScope AI Analyzer

## 1. Project Overview
**Name:** VideoScope
**Goal:** A Django-based module within the Antigravity ecosystem that processes short videos (80-100s), detects scene changes, identifies characters, and tracks character continuity across outfit changes using Multimodal AI.
**Key Feature:** "Persistent Identity Tracking" - The system must recognize that a character is the same person even if they change clothes between scenes, utilizing facial/body feature reasoning over pixel matching.

## 2. Tech Stack & Architecture
* **Backend:** Python 3.10+, Django 5.x (Antigravity Boilerplate).
* **API Framework:** Django Rest Framework (DRF).
* **Asynchronous Task Queue:** Celery + Redis (Mandatory for video processing).
* **AI Engine:** Google Gemini 1.5 Pro (via `google-generativeai` SDK).
    * *Reason:* Supports native video ingestion and long-context reasoning for continuity.
* **Frontend:** React (embedded in Django templates or SPA), TailwindCSS.
* **Storage:** AWS S3 (or local media for dev) for video files.
* **Database:** PostgreSQL (JSONB fields will be used for flexible AI outputs).

## 3. Data Models (Schema)

The AI Agents should generate `models.py` based on this structure:

### A. `VideoProject`
* `id`: UUID
* `user`: ForeignKey (User)
* `video_file`: FileField
* `title`: CharField
* `status`: CharField (Choices: PENDING, PROCESSING, COMPLETED, FAILED)
* `upload_date`: DateTime
* `duration_seconds`: FloatField (nullable)
* `ai_raw_response`: JSONField (Stores the raw JSON output from Gemini for backup)

### B. `Character`
* `id`: UUID
* `project`: ForeignKey (VideoProject)
* `internal_id`: String (e.g., "char_01") - mapped from AI response.
* `name`: CharField (e.g., "Main Protagonist", "Police Officer").
* `description`: TextField (Physical features: "Tall, brown hair, scar on cheek").
* *Note:* This table stores the *Identity*. If "John" changes clothes, he is still one row in this table.

### C. `Scene`
* `id`: UUID
* `project`: ForeignKey (VideoProject)
* `order`: IntegerField
* `start_time`: String (e.g., "00:00:15")
* `end_time`: String
* `location`: CharField (e.g., "Kitchen")
* `summary`: TextField

### D. `Action` (or CharacterAppearance)
* `id`: UUID
* `scene`: ForeignKey (Scene)
* `character`: ForeignKey (Character)
* `action_description`: TextField (e.g., "Drinking coffee angrily")
* `outfit_description`: TextField (e.g., "Blue Pajamas")
* `continuity_note`: TextField (e.g., "Same character as char_01, but changed outfit")

## 4. AI Pipeline Flow (Backend Logic)

1.  **Ingestion:** User uploads video via API.
2.  **Trigger:** Django signal triggers a Celery task `analyze_video_task(project_id)`.
3.  **Processing (The "Brain"):**
    * Upload video to Google AI File API (`genai.upload_file`).
    * Wait for state to be `ACTIVE`.
    * Send video + `SYSTEM_PROMPT` to Gemini 1.5 Pro.
    * Receive strictly formatted JSON.
4.  **Parsing:**
    * Parse JSON.
    * Create `Character` objects (Unique IDs).
    * Create `Scene` objects.
    * Create `Action` objects linking Scene and Character.
5.  **Completion:** Update `VideoProject` status to `COMPLETED`.

## 5. Prompt Strategy (System Prompt)

**This prompt must be used in the Python AI Service:**

> "You are an expert Video Continuity Analyst. Your job is to analyze this video file and extract structured data about scenes and characters.
>
> **CRITICAL INSTRUCTIONS FOR CHARACTER CONTINUITY:**
> 1.  **Identity over Outfit:** Focus on facial features, hair, build, and context to identify characters.
> 2.  **Re-ID Challenge:** If a character appears in Scene 1 wearing a Suit, and in Scene 3 wearing Pajamas, you MUST identify them as the SAME `character_id`. Do not create a new character just because the clothes changed.
> 3.  **Output Format:** You must return valid JSON only. No markdown formatting, no preamble.
>
> **JSON Structure:**
> ```json
> {
>   "characters": [
>     {"id": "c1", "name": "The Detective", "visual_traits": "..."}
>   ],
>   "scenes": [
>     {
>       "start": "00:00", "end": "00:15", "location": "...",
>       "events": [
>         {
>           "character_id": "c1",
>           "action": "...",
>           "outfit": "Trench coat",
>           "is_outfit_change": false
>         }
>       ]
>     },
>     {
>       "start": "00:45", "end": "01:00", "location": "...",
>       "events": [
>         {
>           "character_id": "c1", 
>           "action": "...", 
>           "outfit": "Hospital Gown",
>           "is_outfit_change": true
>         }
>       ]
>     }
>   ]
> }
> ```

## 6. API Endpoints (URL Spec)

* `POST /api/videos/upload/` -> Uploads file, returns ID.
* `GET /api/videos/{id}/status/` -> Returns processing status (percent or state).
* `GET /api/videos/{id}/results/` -> Returns full nested JSON of Scenes -> Actions -> Characters.

## 7. Frontend Requirements (UI/UX)

* **State Management:** Use React Query or standard `useEffect` to poll the status endpoint every 3 seconds while processing.
* **Layout:**
    * **Left Column:** Video Player (HTML5 Video tag).
    * **Bottom Row:** Interactive Timeline. Segments colored by Scene. Clicking a segment seeks the video player.
    * **Right Column:** "Analysis Panel".
        * Tab 1: **Scenes** (Scrollable list of cards).
        * Tab 2: **Characters** (List of detected faces/people with metadata about their outfit changes).
