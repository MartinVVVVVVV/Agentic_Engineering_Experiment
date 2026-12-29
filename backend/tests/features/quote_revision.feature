@AE-17
Feature: Preserve and compare quote revisions

  @AE-17-01
  Scenario: Evaluate a revision after confirmed facts change
    Given a session contains a priced revision and new confirmed inputs
    When the adviser requests a revised quote
    Then a new evaluated revision captures its own input snapshot and provenance, and the original remains unchanged

  @AE-17-02
  Scenario: Resume revision history
    Given an adviser owns a session with more than one evaluated revision
    When the adviser signs in again and resumes it
    Then the permitted revisions and their exact results are available in history

  @AE-17-03
  Scenario: Protect history on repeat or failed writes
    Given a previous priced revision exists and the next request is repeated or fails
    When the platform handles the request
    Then the repeat creates no duplicate result and the prior priced revision remains retrievable unchanged
