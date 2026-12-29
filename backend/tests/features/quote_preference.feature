@AE-18
Feature: Record an authorised preferred quote

  @AE-18-01
  Scenario: Choose a valid priced revision
    Given the adviser owns the session and an evaluated revision is priced and valid
    When the adviser selects that revision
    Then one current preference binds the revision, actor and time and an authorised handoff reference is available

  @AE-18-02
  Scenario: Reject invalid or foreign selection
    Given a candidate revision is expired, incomplete, failed or from another session
    When selection is requested
    Then the platform rejects it without granting a handoff or replacing a valid preference

  @AE-18-03
  Scenario: Preserve one current preference across repeat selections
    Given the session already has a current preference
    When the same request is retried or a different valid revision is successfully selected
    Then there is at most one current valid preference and prior selection history is preserved
