@AE-20
Feature: Quote Endowment alongside a saved life quote

  @AE-20-01
  Scenario: Reuse permitted common facts for Endowment
    Given an adviser owns a workspace with a saved life quote and confirmed reusable facts
    When the adviser starts a mock Endowment quote
    Then only permitted confirmed facts are reused and the adapter displays the source amounts, conditions and supplied fees

  @AE-20-02
  Scenario: Record a valid Endowment preference
    Given the Endowment session has a valid priced source revision
    When the adviser selects it
    Then the preference is tied to that Endowment session and the existing life history is unchanged

  @AE-20-03
  Scenario: Preserve a life quote through Endowment failure
    Given a workspace has a successful saved life quote
    When the Endowment call times out or returns an invalid envelope
    Then the Endowment session reports a safe correlated fault without invented pricing and the life quote remains unchanged
