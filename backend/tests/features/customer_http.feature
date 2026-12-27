@AE-9
Feature: Retrieve permitted facts over the synthetic Customer HTTP contract

  @AE-9-01
  Scenario: Return permitted customer facts
    When the adapter looks up an authorised synthetic reference over HTTP
    Then it returns only the allowed observed age and source provenance

  @AE-9-02
  Scenario: Keep lookup outcomes distinct
    When the adapter looks up a missing, denied or invalid reference
    Then each outcome is distinct and contains no customer facts

  @AE-9-03
  Scenario: Indicate missing or stale facts
    When the adapter looks up absent, exactly thirty-day-old and older observations
    Then the observation states are missing, fresh and stale in that order

  @AE-9-04
  Scenario: Handle Customer API faults safely
    When the Customer mock delays, returns malformed data or fails
    Then the adapter returns a safe correlated dependency failure without facts
