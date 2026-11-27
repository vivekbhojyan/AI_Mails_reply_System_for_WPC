# n8n Workflow Automation Guide

This directory provides the optional n8n workflow template for orchestrating incoming Gmail triggers, routing through the Python FastAPI RAG pipeline, and logging processing results.

## Workflow Overview

```
Gmail Trigger (polling unread emails)
      │
      ▼
Filter Automated & Spam Senders
      │
      ▼
Format Email Payload
      │
      ▼
HTTP Request -> FastAPI POST /api/assistant/process-email
      │
      ├── [Status: review_required] ──> Log Human Escalation Alert
      └── [Status: draft_created]  ──> Log Draft Generated Successfully
```

> **Important Architecture Note:**  
> The Python FastAPI backend owns draft creation (`auto_create_draft: true`), linking the draft directly to the original Gmail thread ID using the Google OAuth credentials stored in MongoDB. This ensures zero duplicate drafts are created.

## How to Import & Run in n8n

1. Open your n8n workspace (e.g. `http://localhost:5678`).
2. Go to **Workflows** > **Add Workflow** > Click the three dots `...` > **Import from File**.
3. Select `n8n/workflows/gmail_assistant_workflow.json`.
4. Connect your **Google Gmail OAuth2 Credential** in the `Gmail Trigger` node.
5. In the `FastAPI RAG Pipeline` HTTP node, configure the endpoint URL to point to your FastAPI host (default: `http://localhost:8000/api/assistant/process-email`).
6. Activate the workflow.

## Example Request Payload sent from n8n to FastAPI

```json
{
  "message_id": "18e47b92f9a2",
  "thread_id": "18e47b92f9a2",
  "sender": "sarah.jenkins@example.com",
  "sender_name": "Sarah Jenkins",
  "subject": "Return request for NovaBook Air 14",
  "body": "I received my NovaBook Air 14 8 days ago. Am I eligible for a full refund?",
  "auto_create_draft": true
}
```

## Example FastAPI Response returned to n8n

```json
{
  "success": true,
  "email": {
    "message_id": "18e47b92f9a2",
    "thread_id": "18e47b92f9a2",
    "status": "draft_created",
    "generated_draft_id": "r-89240182491",
    "analysis": {
      "intent": "refund_request",
      "primary_question": "Am I eligible for a full refund?",
      "entities": {
        "product": "NovaBook Air 14",
        "purchase_age_days": 8
      },
      "requires_human_review": false
    },
    "generated_response": {
      "subject": "Re: Return request for NovaBook Air 14",
      "sources": [
        {
          "document": "02_Refund_Return_Policy.pdf",
          "page": 1
        }
      ],
      "confidence": "high"
    }
  }
}
```
