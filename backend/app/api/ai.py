import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.repositories.ai import AIConversationRepository, AIMessageRepository, AIFeedbackRepository
from app.repositories.customer import CustomerRepository
from app.repositories.ticket import TicketRepository
from app.models import AIConversation, AIMessage, AIFeedback, TicketCategory, TicketPriority
from app.services.ai_service import AIService
from app.services.rag_service import RAGService
from app.services.ticket_service import TicketService
from app.services.notification_service import NotificationService
from app.schemas.ai import (
    ChatMessageRequest, ChatMessageResponse, ConversationOut, MessageOut,
    AIFeedbackRequest, TicketDraftFromAI, KnowledgeSource,
)
from app.schemas.tickets import TicketCreate

router = APIRouter()


@router.post("/chat", response_model=ChatMessageResponse)
async def chat(req: ChatMessageRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    customer = CustomerRepository(db).get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer profile not found")

    conv_id = uuid.UUID(req.conversation_id) if req.conversation_id else None
    conversation = None
    if conv_id:
        conversation = AIConversationRepository(db).get_by_id(conv_id)
        if not conversation or conversation.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    if not conversation:
        conversation = AIConversation(
            id=conv_id or uuid.uuid4(), customer_id=customer.id,
            title=req.message[:80], status="active", escalated=False,
        )
        AIConversationRepository(db).create(conversation)

    user_msg = AIMessage(
        id=uuid.uuid4(), conversation_id=conversation.id, role="user", content=req.message,
    )
    AIMessageRepository(db).create(user_msg)

    ai_service = AIService(db=db)
    result = await ai_service.chat(str(customer.id), req.message, str(conversation.id))

    ai_msg = AIMessage(
        id=uuid.uuid4(), conversation_id=conversation.id, role="assistant",
        content=result["message"],
        sources=[{"document_id": s["document_id"], "title": s["document_title"], "category": s["category"]} for s in result["sources"]],
    )
    AIMessageRepository(db).create(ai_msg)

    conversation.updated_at = datetime.now(timezone.utc)
    db.commit()

    return ChatMessageResponse(
        message=result["message"],
        conversation_id=str(conversation.id),
        message_id=str(ai_msg.id),
        sources=[KnowledgeSource(document_id=s["document_id"], title=s["document_title"], category=s["category"]) for s in result["sources"]],
        escalation_suggested=result["escalation_suggested"],
    )


@router.get("/conversations", response_model=List[ConversationOut],
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def list_conversations(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    customer = CustomerRepository(db).get_by_user_id(current_user.id)
    if not customer:
        convs = db.query(AIConversation).order_by(AIConversation.updated_at.desc()).limit(100).all()
    else:
        convs = AIConversationRepository(db).get_by_customer(customer.id)
    return [ConversationOut(**c.__dict__) for c in convs]


@router.get("/conversations/{conv_id}/messages", response_model=List[MessageOut],
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def get_messages(conv_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = AIConversationRepository(db).get_by_id(uuid.UUID(conv_id))
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    role_name = current_user.role.name if current_user.role else None
    if role_name == "Customer":
        customer = CustomerRepository(db).get_by_user_id(current_user.id)
        if not customer or conversation.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your conversation")
    msgs = AIMessageRepository(db).get_by_conversation(uuid.UUID(conv_id))
    return [MessageOut(**m.__dict__) for m in msgs]


@router.post("/feedback", status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def submit_feedback(feedback: AIFeedbackRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    customer = CustomerRepository(db).get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer profile not found")
    fb = AIFeedback(
        id=uuid.uuid4(), conversation_id=uuid.UUID(feedback.conversation_id),
        message_id=uuid.UUID(feedback.message_id) if feedback.message_id else None,
        customer_id=customer.id, helpful=feedback.helpful, resolved=feedback.resolved, comment=feedback.comment,
    )
    AIFeedbackRepository(db).create(fb)
    return {"message": "Feedback recorded"}


@router.post("/ticket-draft", response_model=dict,
             dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def ticket_draft(draft: TicketDraftFromAI, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    customer = CustomerRepository(db).get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer profile not found")
    return {
        "subject": draft.subject,
        "description": draft.description,
        "suggested_category": draft.suggested_category,
        "suggested_priority": draft.suggested_priority,
        "customer": {"id": str(customer.id), "name": customer.name, "email": customer.email},
        "conversation_id": draft.conversation_id,
        "ai_summary": draft.ai_summary,
    }


@router.post("/ticket-draft/submit", response_model=dict,
             dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def submit_ticket_from_ai(draft: TicketDraftFromAI, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    customer = CustomerRepository(db).get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer profile not found")
    category = db.query(TicketCategory).filter(TicketCategory.name == draft.suggested_category).first() if draft.suggested_category else None
    priority = db.query(TicketPriority).filter(TicketPriority.name == draft.suggested_priority).first() if draft.suggested_priority else None
    ticket_in = TicketCreate(subject=draft.subject, description=draft.description,
                             category_id=str(category.id) if category else None,
                             priority_id=str(priority.id) if priority else None)
    service = TicketService(db)
    ticket = service.create_ticket(
        customer.id, ticket_in.model_dump(),
        ai_conversation_id=uuid.UUID(draft.conversation_id),
        ai_summary=draft.ai_summary,
        suggested_category=draft.suggested_category,
        suggested_priority=draft.suggested_priority,
        source="ai",
    )
    conv = AIConversationRepository(db).get_by_id(uuid.UUID(draft.conversation_id))
    if conv:
        conv.escalated = True
        conv.escalated_at = datetime.now(timezone.utc)
        conv.ticket_id = ticket.id
        db.commit()
    NotificationService(db).notify_ticket_created(ticket, customer)
    return {"message": "Ticket created from AI conversation", "ticket_number": ticket.ticket_number, "ticket_id": str(ticket.id)}
