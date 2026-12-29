@AE-16
Feature: Complete the first synthetic life quote

  @AE-16-01
  Scenario: Advance using accessible dynamic questions
    Given a keyboard-only adviser has an authorised life session requiring information
    When they enter a valid answer and submit it
    Then the next engine question or outcome is announced with labelled controls and perceivable focus

  @AE-16-02
  Scenario: Show an indicative quote with the engine's terms
    Given the engine returns a valid priced result
    When the adviser views it
    Then the premium, currency, cover, term, conditions and validity match the source result
    And the quote is marked synthetic and non-binding
    And a missing fee is not represented as zero

  @AE-16-03
  Scenario Outline: Show the correct next action for a non-priced result
    Given an authorised evaluation returns <outcome>
    When the adviser views the result
    Then it shows the corresponding next action and no premium

    Examples:
      | outcome             |
      | a referral          |
      | a technical failure |

  @AE-16-04
  Scenario: Stop an unchanged submission from looping
    Given an authorised session is waiting for an answer
    When the adviser resubmits unchanged facts
    Then the interface presents an actionable no-progress message without repeating evaluation indefinitely
