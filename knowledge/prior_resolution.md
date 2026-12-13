# Historical resolved issue — empty reporting period
Document ID: HIST-001 | Status: resolved | Owner: Engineering
Source: synthetic historical example, not a claim of prior real deployment.

A previous empty reporting period returned null instead of zero. The resolution used COALESCE on the aggregation. Preserve this behaviour during changes to collection logic. This history does not prove that current wrong-total reports have the same cause.
