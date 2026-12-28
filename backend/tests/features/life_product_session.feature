@AE-15
Feature: Route a synthetic life product session

  @AE-15-01
  Scenario: Route a supported product in a confirmed workspace
    Given an authorised adviser owns a saved workspace with a confirmed snapshot
    When the adviser starts a Life session and requests evaluation
    Then the session is bound to that snapshot and returns the Life outcome

  @AE-15-02
  Scenario: Reject an unsupported product
    Given an authorised adviser owns a saved workspace
    When the adviser submits an unsupported product
    Then the request returns an explicit unsupported outcome

  @AE-15-03
  Scenario: Deny access to a foreign workspace
    Given a different adviser owns a workspace
    When the adviser attempts to evaluate a session in that workspace
    Then the service discloses no workspace data and invokes no evaluator

  @AE-15-04
  Scenario: Preserve authoritative pricing
    Given a Life session has complete supported product inputs
    When the adviser requests evaluation
    Then the session returns the exact engine premium, currency, terms and validity
