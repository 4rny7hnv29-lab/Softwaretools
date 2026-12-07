*** Settings ***
Documentation     Acceptance tests for the Reserving Stock prototype.
...               AC-01 is data driven (test template), as planned in the group planning.
Library           PlannerLibrary.py

*** Test Cases ***                       STOCK    RECIPE 1       RECIPE 2       RESERVED    SHOP LIST
AC-01 Two pasta meals, 500 g stock       500      pasta_bake     pasta_pesto    500         300
    [Tags]    AC-01    R-01
    [Template]    Two Meals Against Stock
AC-01 Two pasta meals, enough stock      800      pasta_bake     pasta_pesto    800         0
    [Tags]    AC-01    R-01
    [Template]    Two Meals Against Stock
AC-01 Two pasta meals, no stock          0        pasta_bake     pasta_pesto    0           800
    [Tags]    AC-01    R-01
    [Template]    Two Meals Against Stock
AC-01 Boundary, stock equals one meal    400      pasta_bake     pasta_pesto    400         400
    [Tags]    AC-01    R-01
    [Template]    Two Meals Against Stock

Chicken example from the reflection: 2 x 400 g with 600 g
    [Tags]    AC-01    R-01
    Stock Is    chicken=600    rice=1000    tomato=6
    Plan Meal    chicken_curry
    ${missing}=    Plan Meal    chicken_salad
    Should Be Equal As Integers    ${missing}[chicken]    200
    Reserved Should Be    chicken    600
    Shopping List Should Show    chicken    200

AC-02 Cancelling a meal releases the reservation and updates the list
    [Tags]    AC-02
    Stock Is    pasta=500    cheese=200    tomato=6
    Plan Meal    pasta_bake
    Plan Meal    pasta_pesto
    Shopping List Should Show    pasta    300
    Cancel Meal Number    1
    Reserved Should Be    pasta    400
    Shopping List Should Show    pasta    0

AC-02 Cancelling an unknown meal is rejected
    [Tags]    AC-02
    Stock Is    pasta=500
    Cancelling Unknown Meal Should Fail    99

Issue 1 A purchase goes to the meal that was planned first
    [Tags]    AC-01    R-01    issue-1
    Stock Is    pasta=500    cheese=200    tomato=6
    Plan Meal    pasta_bake
    Plan Meal    pasta_pesto
    Add Purchase    pasta    300
    Shopping List Should Show    pasta    0
    ${missing}=    Plan Meal    pasta_pesto
    Should Be Equal As Integers    ${missing}[pasta]    400
    Reserved Should Never Exceed Stock

AC-04 Only the owner can cancel or cook a meal
    [Tags]    AC-04
    Stock Is    pasta=500    cheese=200    tomato=6
    Plan Meal As    max    pasta_bake
    Cancelling As Someone Else Should Be Forbidden    1    joao
    Cooking As Someone Else Should Be Forbidden    1    sohrab
    Reserved Should Be    pasta    400
    Cancel Meal Number As    1    max
    Reserved Should Be    pasta    0

AC-03 Cooking reduces stock and never makes it negative
    [Tags]    AC-03    R-01
    Stock Is    pasta=500    cheese=200    tomato=6
    Plan Meal    pasta_bake
    Plan Meal    pasta_pesto
    Cook Meal Number    1
    Stock Should Be    pasta    100
    Cook Meal Number    2
    Stock Should Be    pasta    0
    Reserved Should Never Exceed Stock

*** Keywords ***
Two Meals Against Stock
    [Arguments]    ${stock}    ${recipe1}    ${recipe2}    ${reserved}    ${shopping}
    Stock Is    pasta=${stock}    cheese=200    tomato=6
    Plan Meal    ${recipe1}
    Plan Meal    ${recipe2}
    Reserved Should Be    pasta    ${reserved}
    Shopping List Should Show    pasta    ${shopping}
    Reserved Should Never Exceed Stock
