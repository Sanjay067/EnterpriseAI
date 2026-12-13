"""Unit tests for newly wired API route schemas and invariant protections."""

import uuid
import pytest
from pydantic import ValidationError
from server.api.routes.query import QueryRequest
from server.api.routes.admin import KBProvisionRequest, ApprovalDecisionRequest


def test_query_request_scoped_kbs_schema():
    """Verify QueryRequest accepts scope_kbs list and defaults to None."""
    user_id = uuid.uuid4()
    org_id = uuid.uuid4()
    kb1 = uuid.uuid4()
    kb2 = uuid.uuid4()

    # Default without scope_kbs
    req_default = QueryRequest(user_id=user_id, org_id=org_id, query="What is the exam policy?")
    assert req_default.scope_kbs is None
    assert req_default.synthesize is True

    # With explicit scoped KBs
    req_scoped = QueryRequest(
        user_id=user_id,
        org_id=org_id,
        query="What is the exam policy?",
        scope_kbs=[kb1, kb2],
    )
    assert req_scoped.scope_kbs == [kb1, kb2]


def test_kb_provision_request_write_mode_schema():
    """Verify KBProvisionRequest supports write_mode defaulting to approval."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()

    req_default = KBProvisionRequest(org_id=org_id, name="Test KB", created_by=user_id)
    assert req_default.write_mode == "approval"

    req_direct = KBProvisionRequest(
        org_id=org_id,
        name="Direct KB",
        created_by=user_id,
        write_mode="direct",
    )
    assert req_direct.write_mode == "direct"


def test_approval_decision_request_schema():
    """Verify ApprovalDecisionRequest accepts reviewer_id and valid decision strings."""
    reviewer_id = uuid.uuid4()
    req = ApprovalDecisionRequest(decision="approve", reviewer_id=reviewer_id)
    assert req.decision == "approve"
    assert req.reviewer_id == reviewer_id


def test_direct_ingest_request_amendment_schema():
    """Verify DirectIngestRequest supports block_type and base_block_id for amendments."""
    from server.api.routes.ingestion import DirectIngestRequest

    kb_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    base_block_id = uuid.uuid4()

    req = DirectIngestRequest(
        kb_id=kb_id,
        actor_id=actor_id,
        data_plane="document",
        payload="Amended SOP Clause 4.2",
        title="SOP-801 Rev B",
        block_type="amendment",
        base_block_id=base_block_id,
        direct_push=False,
    )
    assert req.block_type == "amendment"
    assert req.base_block_id == base_block_id
    assert req.direct_push is False


def test_document_submission_request_amendment_schema():
    """Verify DocumentSubmissionRequest in admin.py supports block_type and base_block_id."""
    from server.api.routes.admin import DocumentSubmissionRequest

    kb_id = uuid.uuid4()
    author_id = uuid.uuid4()
    base_block_id = uuid.uuid4()

    req = DocumentSubmissionRequest(
        kb_id=kb_id,
        author_id=author_id,
        title="SOP-801 Rev B",
        content="Amended cleanroom sterilization spec",
        block_type="amendment",
        base_block_id=base_block_id,
        direct_push=True,
    )
    assert req.block_type == "amendment"
    assert req.base_block_id == base_block_id
    assert req.direct_push is True

