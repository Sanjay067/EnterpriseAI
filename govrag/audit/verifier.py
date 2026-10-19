"""Audit chain verification and cryptographic checkpoint validator."""

import hashlib
import hmac
import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from govrag.db.models.audit import AuditEventModel, AuditCheckpoint


class ChainVerificationError(Exception):
    """Raised when audit chain integrity is broken."""
    pass


class AuditVerifier:
    """Verifies SHA-256 chain continuity and cryptographic checkpoints."""

    @staticmethod
    def compute_event_hash(
        seq: int,
        prev_hash: str,
        actor_id: str | None,
        action: str,
        target_type: str | None,
        target_id: str | None,
        outcome: str,
        ts_iso: str,
    ) -> str:
        canonical_dict = {
            "seq": seq,
            "prev_hash": prev_hash,
            "actor_id": actor_id,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "outcome": outcome,
            "ts": ts_iso,
        }
        canonical_json = json.dumps(canonical_dict, sort_keys=True)
        return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    @classmethod
    async def verify_chain(
        cls,
        session: AsyncSession,
        start_seq: int = 1,
        end_seq: int | None = None,
    ) -> bool:
        """Scan audit_events and verify every row's prev_hash and event_hash."""
        stmt = select(AuditEventModel).where(AuditEventModel.seq >= start_seq).order_by(AuditEventModel.seq.asc())
        if end_seq is not None:
            stmt = stmt.where(AuditEventModel.seq <= end_seq)

        result = await session.execute(stmt)
        events = result.scalars().all()

        expected_prev_hash = "0000000000000000000000000000000000000000000000000000000000000000"
        expected_seq = start_seq

        for ev in events:
            if ev.seq != expected_seq:
                raise ChainVerificationError(
                    f"Sequence gap detected! Expected seq={expected_seq}, got seq={ev.seq}"
                )

            if ev.seq > 1 and ev.prev_hash != expected_prev_hash:
                raise ChainVerificationError(
                    f"Hash broken at seq={ev.seq}! prev_hash={ev.prev_hash} != expected={expected_prev_hash}"
                )

            recomputed_hash = cls.compute_event_hash(
                seq=ev.seq,
                prev_hash=ev.prev_hash,
                actor_id=str(ev.actor_id) if ev.actor_id else None,
                action=ev.action,
                target_type=ev.target_type,
                target_id=ev.target_id,
                outcome=ev.outcome,
                ts_iso=ev.ts.isoformat(),
            )

            if recomputed_hash != ev.event_hash:
                raise ChainVerificationError(
                    f"Event hash mismatch at seq={ev.seq}! Computed={recomputed_hash}, stored={ev.event_hash}"
                )

            expected_prev_hash = ev.event_hash
            expected_seq += 1

        return True

    @staticmethod
    def sign_checkpoint(seq: int, event_hash: str, secret_key: str) -> str:
        """Create HMAC-SHA256 signature for checkpoint anchoring."""
        payload = f"{seq}:{event_hash}".encode("utf-8")
        return hmac.new(secret_key.encode("utf-8"), payload, hashlib.sha256).hexdigest()

    @classmethod
    def verify_checkpoint(
        cls, checkpoint: AuditCheckpoint, secret_key: str
    ) -> bool:
        """Verify HMAC-SHA256 signature of external checkpoint."""
        expected_sig = cls.sign_checkpoint(
            checkpoint.seq, checkpoint.event_hash, secret_key
        )
        return hmac.compare_digest(expected_sig, checkpoint.signature)
