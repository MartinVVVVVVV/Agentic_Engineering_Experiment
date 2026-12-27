@AE-10
Feature: Confirm available customer facts

  @AE-10-01
  Scenario: Review a source observation and explicitly confirm the permitted age
    Given the mock Customer adapter supplies a stale observation
    When an authorised adviser reviews the provenance and confirms an age
    Then the workspace stores their confirmed age and the observation provenance

  @AE-10-02
  Scenario: Distinguish lookup failures safely
    Given a missing, denied, or technically unavailable lookup
    When the adviser calls the authorised lookup endpoint
    Then the adviser receives a safe outcome and no confirmed facts are saved

  @AE-10-03 @AE-10-04
  Scenario: Save an explicit prospect and preserve historical facts
    Given an adviser deliberately chooses the prospect path
    When they save a prospect twice with different age answers
    Then each confirmation has a distinct immutable snapshot and Customer is never called

  @AE-10-05
  Scenario: Use keyboard-accessible confirmation controls
    Given a keyboard-only adviser
    When they select a path and review validation or confirmation
    Then controls have native labels and status is announced
