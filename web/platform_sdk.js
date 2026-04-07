export class NoProofNoShareClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }

  async health() {
    const res = await fetch(`${this.baseUrl}/health`);
    return res.json();
  }

  async fingerprintFile(file) {
    const buffer = await file.arrayBuffer();
    const hashBuffer = await crypto.subtle.digest("SHA-256", buffer);
    const bytes = Array.from(new Uint8Array(hashBuffer));
    return bytes.map((b) => b.toString(16).padStart(2, "0")).join("");
  }

  async createShareRequest({ file, participantIds, requesterParticipantId, context = {}, expiresInMinutes = 30 }) {
    const contentFingerprint = await this.fingerprintFile(file);
    const payload = {
      content_fingerprint: contentFingerprint,
      is_sensitive: true,
      participant_ids: participantIds,
      requester_participant_id: requesterParticipantId,
      context: {
        platform: context.platform || "web",
        share_type: context.share_type || "upload",
        audience: context.audience || "private",
        extra: context.extra || {}
      },
      expires_in_minutes: expiresInMinutes
    };

    const res = await fetch(`${this.baseUrl}/share-requests`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      throw new Error(`Failed to create share request: ${res.status}`);
    }
    return res.json();
  }

  async getShareRequest(requestId) {
    const res = await fetch(`${this.baseUrl}/share-requests/${requestId}`);
    if (!res.ok) throw new Error(`Share request not found: ${requestId}`);
    return res.json();
  }

  async getDecision(requestId) {
    const res = await fetch(`${this.baseUrl}/share-requests/${requestId}/decision`, { method: "POST" });
    if (!res.ok) throw new Error(`Failed to get decision for: ${requestId}`);
    return res.json();
  }

  async approve({ requestId, participantId, challengeToken, visualMatchConfidence, signedReceipt = null }) {
    const res = await fetch(`${this.baseUrl}/share-requests/${requestId}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        participant_id: participantId,
        challenge_token: challengeToken,
        visual_match_confidence: visualMatchConfidence,
        signed_receipt: signedReceipt
      })
    });

    if (!res.ok) throw new Error(`Approval failed for: ${participantId}`);
    return res.json();
  }

  async deny({ requestId, participantId, challengeToken, reason = "Participant denied request" }) {
    const res = await fetch(`${this.baseUrl}/share-requests/${requestId}/deny`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        participant_id: participantId,
        challenge_token: challengeToken,
        reason
      })
    });

    if (!res.ok) throw new Error(`Deny failed for: ${participantId}`);
    return res.json();
  }

  async evaluateParticipantMatch({ shareRequestId, participantId, contentFingerprint, visualReferenceId = null, claimedIdentityId = null }) {
    const res = await fetch(`${this.baseUrl}/participant-match/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        share_request_id: shareRequestId,
        participant_id: participantId,
        content_fingerprint: contentFingerprint,
        visual_reference_id: visualReferenceId,
        claimed_identity_id: claimedIdentityId
      })
    });

    if (!res.ok) throw new Error(`Participant match evaluation failed for: ${participantId}`);
    return res.json();
  }

  async waitForFinalDecision(requestId, intervalMs = 1500, timeoutMs = 30000) {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      const result = await this.getDecision(requestId);
      if (result.status !== "PENDING") {
        return result;
      }
      await new Promise((resolve) => setTimeout(resolve, intervalMs));
    }
    throw new Error("Timed out waiting for final decision");
  }
}
