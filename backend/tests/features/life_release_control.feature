@AE-14
Feature: Control synthetic life pricing releases

  @AE-14-01
  Scenario: Activate a verified release
    Given an authorised operator has two reviewed effective releases
    When the operator activates an approved release
    Then it becomes the single active release and the operation is audited

  @AE-14-02
  Scenario: Refuse an unusable activation
    Given an authorised operator has two reviewed effective releases
    When the operator requests an unapproved release after activating a valid one
    Then the previous active release remains selected

  @AE-14-03
  Scenario: Roll back without rewriting history
    Given an authorised operator has two reviewed effective releases
    When the operator activates both releases in turn and rolls back
    Then the previous release becomes active and all three audit records are retained
