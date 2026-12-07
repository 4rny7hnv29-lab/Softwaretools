*** Settings ***
Documentation     Lecture 4: equivalence classes and boundary values for AC-01 / R-01.
...               X = pasta in stock, Y = pasta per meal, two meals are planned.
...               Classes X: <0 (invalid), 0, 1-399, 400-799, >=800.
...               Classes Y: <=0 (invalid), 1-200, 201-400, 401-800.
...               Strategy: weak robust (every valid class once, each invalid class
...               once with the other input valid) plus boundary values around 400 and 800.
Library           PlannerLibrary.py
Test Template     Two Meals With Stock And Need

*** Test Cases ***                      STOCK X    NEED Y    RESERVED    SHOPPING LIST
T1 X=0 (empty stock), Y in 1-200        0          100       0           200
    [Tags]    AC-01    R-01    weak-robust
T2 X in 1-399, Y in 201-400             200        300       200         400
    [Tags]    AC-01    R-01    weak-robust
T3 X in 400-799, Y in 201-400 (AC-01)   500        400       500         300
    [Tags]    AC-01    R-01    weak-robust
T4 X >= 800, Y in 401-800               900        600       900         300
    [Tags]    AC-01    R-01    weak-robust
B1 X=399 just below one meal            399        400       399         401
    [Tags]    AC-01    R-01    boundary
B2 X=400 exactly one meal               400        400       400         400
    [Tags]    AC-01    R-01    boundary
B3 X=401 just above one meal            401        400       401         399
    [Tags]    AC-01    R-01    boundary
B4 X=799 just below two meals           799        400       799         1
    [Tags]    AC-01    R-01    boundary
B5 X=800 exactly two meals              800        400       800         0
    [Tags]    AC-01    R-01    boundary
B6 X=801 just above two meals           801        400       800         0
    [Tags]    AC-01    R-01    boundary

T5 X < 0 is rejected (invalid stock)
    [Tags]    R-01    weak-robust    invalid    issue-2
    [Template]    NONE
    Setup Should Be Rejected    -1    300

T6 Y = 0 is rejected (invalid recipe amount)
    [Tags]    AC-01    weak-robust    invalid    issue-2
    [Template]    NONE
    Setup Should Be Rejected    500    0

*** Keywords ***
Two Meals With Stock And Need
    [Arguments]    ${stock}    ${need}    ${reserved}    ${shopping}
    Stock And Recipe Are    ${stock}    ${need}
    Plan Meal    test_meal
    Plan Meal    test_meal
    Reserved Should Be    pasta    ${reserved}
    Shopping List Should Show    pasta    ${shopping}
    Reserved Should Never Exceed Stock
