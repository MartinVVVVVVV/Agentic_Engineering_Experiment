@AE-8
Feature: Save and resume an adviser-owned synthetic workspace

  @AE-8-01
  Scenario: Resume a workspace after signing in again
    Given an authorised adviser with a new workspace
    When the adviser saves permitted draft facts, signs out and signs back in
    Then the same workspace opens with the saved data and status

  @AE-8-02
  Scenario: Deny out-of-scope workspace access
    Given a saved workspace and a user outside its authorised scope
    When the user attempts to reopen it
    Then no workspace data is disclosed

  @AE-8-03
  Scenario: Reject stale workspace updates
    Given two views of a saved workspace and a successful update from one
    When the other attempts to save its stale state
    Then the service rejects the stale write and keeps the last accepted state
