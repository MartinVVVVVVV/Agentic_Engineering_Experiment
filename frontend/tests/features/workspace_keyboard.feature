@AE-8 @AE-8-04
Feature: Save and reopen a workspace with the keyboard

  Scenario: Save and reopen using the keyboard
    Given a keyboard-only adviser
    When they save and reopen a workspace
    Then the required actions are keyboard-operable and focus and save status are perceivable
