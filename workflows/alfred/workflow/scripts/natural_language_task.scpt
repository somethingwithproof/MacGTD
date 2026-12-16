-- Shared parser. Parsing handlers never create application records.
use AppleScript version "2.4"
use scripting additions
use framework "Foundation"

property contextPattern : "(?<!\\S)@[A-Za-z0-9_-]+(?=\\s|$)"
property projectPattern : "(?<!\\S)\\+[A-Za-z0-9_-]+(?=\\s|$)"
property priorityPattern : "(?<!\\S)![1-3](?=\\s|$)"

on run argv
    if (count of argv) is not 1 then error "Provide one task description"
    return my createSmartTask(my parseTaskInput(item 1 of argv))
end run

on parseTaskInput(inputText)
    set taskData to {originalText:inputText, taskText:"", context:"", project:"", dueDate:missing value, hasDueTime:false, priority:0, notes:""}
    set marker to my findPattern(inputText, contextPattern)
    if marker is not "" then
        set context of taskData to marker
        set inputText to my removePattern(inputText, marker)
    end if
    set marker to my findPattern(inputText, projectPattern)
    if marker is not "" then
        set project of taskData to text 2 thru -1 of marker
        set inputText to my removePattern(inputText, marker)
    end if
    set marker to my findPattern(inputText, priorityPattern)
    if marker is not "" then
        set priority of taskData to text 2 of marker as integer
        set inputText to my removePattern(inputText, marker)
    end if
    set dateInfo to my extractDateTime(inputText)
    set dueDate of taskData to parsedDate of dateInfo
    set hasDueTime of taskData to hasExplicitTime of dateInfo
    set taskText of taskData to my trimText(cleanedText of dateInfo)
    return taskData
end parseTaskInput

on extractDateTime(inputText)
    set parsedDate to missing value
    set cleanedText to inputText
    set weekdayNames to "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    set datePattern to "(?i)(?<!\\S)(?:due:)?(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|today|tomorrow|next week|next (?:" & weekdayNames & ")|" & weekdayNames & ")(?=\\s|$)"
    set dateMatch to my findPattern(inputText, datePattern)
    if dateMatch is not "" then
        set dateWord to ((current application's NSString's stringWithString:dateMatch)'s lowercaseString()) as text
        if dateWord starts with "due:" then set dateWord to text 5 thru -1 of dateWord
        set parsedDate to current date
        set time of parsedDate to 0
        if dateWord is "tomorrow" then
            set parsedDate to parsedDate + days
        else if dateWord is "next week" then
            set parsedDate to parsedDate + 7 * days
        else if dateWord is not "today" then
            if dateWord contains "-" then
                set parsedDate to my parseISODate(dateWord)
            else
                if dateWord starts with "next " then set dateWord to text 6 thru -1 of dateWord
                set parsedDate to my getNextWeekday(dateWord)
            end if
        end if
        set cleanedText to my removePattern(inputText, dateMatch)
    end if
    if my findPattern(cleanedText, "(?i)(?<!\\S)due:[^\\s]+") is not "" then error "Unsupported or invalid due date"
    -- Plain quantities are never times. Bare hours require 'at' or AM/PM.
    -- Match the full clock first so "at 3 PM" cannot be consumed as "at 3".
    set timePattern to "(?i)(?<!\\S)(?:(?:at\\s+)?[0-9]{1,2}(?::[0-9]{2})?\\h*(?:am|pm)|at\\s+[0-9]{1,2}(?::[0-9]{2})?|[0-9]{1,2}:[0-9]{2})(?=\\s|$)"
    set timeMatch to my findPattern(cleanedText, timePattern)
    if timeMatch is not "" then
        set timeWord to my trimText(timeMatch)
        if timeWord starts with "at " then set timeWord to my trimText(text 4 thru -1 of timeWord)
        set secondsOfDay to my parseTime(timeWord)
        if secondsOfDay is missing value then error "Invalid time: " & timeWord
        if parsedDate is missing value then set parsedDate to current date
        set time of parsedDate to secondsOfDay
        set cleanedText to my removePattern(cleanedText, timeMatch)
    end if
    return {parsedDate:parsedDate, cleanedText:cleanedText, hasExplicitTime:(timeMatch is not "")}
end extractDateTime

on parseISODate(dateText)
    if my findPattern(dateText, "^[0-9]{4}-[0-9]{2}-[0-9]{2}$") is "" then error "Invalid ISO date"
    set y to text 1 thru 4 of dateText as integer
    set m to text 6 thru 7 of dateText as integer
    set d to text 9 thru 10 of dateText as integer
    if y < 1900 or m < 1 or m > 12 or d < 1 or d > 31 then error "Invalid ISO date"
    set resultDate to current date
    set day of resultDate to 1
    set year of resultDate to y
    set month of resultDate to m
    set day of resultDate to d
    set time of resultDate to 0
    if year of resultDate is not y or (month of resultDate as integer) is not m or day of resultDate is not d then error "Invalid calendar date"
    return resultDate
end parseISODate

on parseTime(timeStr)
    try
        set timeStr to ((current application's NSString's stringWithString:timeStr)'s lowercaseString()) as text
        if my findPattern(timeStr, "^[0-9]{1,2}(:[0-9]{2})?(?:\\h*(?:am|pm))?$") is "" then return missing value
        set suffix to ""
        if timeStr ends with "am" or timeStr ends with "pm" then
            set suffix to text -2 thru -1 of timeStr
            set timeStr to my trimText(text 1 thru -3 of timeStr)
        end if
        set colonPosition to offset of ":" in timeStr
        set theMinute to 0
        if colonPosition > 0 then
            set theHour to text 1 thru (colonPosition - 1) of timeStr as integer
            set theMinute to text (colonPosition + 1) thru -1 of timeStr as integer
        else
            set theHour to timeStr as integer
        end if
        if theMinute > 59 then return missing value
        if suffix is not "" then
            if theHour < 1 or theHour > 12 then return missing value
            if theHour is 12 then set theHour to 0
            if suffix is "pm" then set theHour to theHour + 12
        else if theHour > 23 then
            return missing value
        end if
        return theHour * hours + theMinute * minutes
    on error
        return missing value
    end try
end parseTime

on getNextWeekday(dayName)
    set names to {"sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"}
    set targetDay to 0
    repeat with i from 1 to 7
        if item i of names is dayName as text then set targetDay to i
    end repeat
    if targetDay is 0 then error "Invalid weekday"
    set today to current date
    set difference to targetDay - (weekday of today as integer)
    if difference ≤ 0 then set difference to difference + 7
    set resultDate to today + difference * days
    set time of resultDate to 0
    return resultDate
end getNextWeekday

on reminderPriority(level)
    if level is 1 then return 1
    if level is 2 then return 5
    if level is 3 then return 9
    if level is 0 then return 0
    error "Priority must be 0, 1, 2, or 3"
end reminderPriority

on createSmartTask(taskData)
    if taskText of taskData is "" then error "Task title cannot be empty"
    set targetList to my getTargetList(taskData)
    set mappedPriority to my reminderPriority(priority of taskData)
    tell application "Reminders"
        set r to make new reminder at end of reminders of targetList with properties {name:(taskText of taskData), priority:mappedPriority}
        try
            if dueDate of taskData is not missing value then set due date of r to dueDate of taskData
            set noteText to ""
            if context of taskData is not "" then set noteText to "Context: " & context of taskData
            if project of taskData is not "" then set noteText to noteText & return & "Project: " & project of taskData
            set body of r to noteText
            return id of r
        on error messageText number errorNumber
            delete r
            error messageText number errorNumber
        end try
    end tell
end createSmartTask

on getTargetList(taskData)
    tell application "Reminders"
        if project of taskData is not "" then
            set listName to project of taskData
            if not (exists list listName) then make new list with properties {name:listName}
            return list listName
        end if
        if context of taskData is not "" then
            set contextName to text 2 thru -1 of (context of taskData)
            if exists list contextName then return list contextName
            if exists list (context of taskData) then return list (context of taskData)
        end if
        if not (exists list "Inbox") then make new list with properties {name:"Inbox"}
        return list "Inbox"
    end tell
end getTargetList

on findPattern(theText, thePattern)
    set valueString to current application's NSString's stringWithString:theText
    set expression to current application's NSRegularExpression's regularExpressionWithPattern:thePattern options:0 |error|:(missing value)
    if expression is missing value then error "Invalid parser expression"
    set found to expression's firstMatchInString:valueString options:0 range:{0, valueString's |length|()}
    if found is missing value then return ""
    return (valueString's substringWithRange:(found's range())) as text
end findPattern

on removePattern(theText, patternText)
    set valueString to current application's NSString's stringWithString:theText
    set escapedMarker to current application's NSRegularExpression's escapedPatternForString:patternText
    set expression to current application's NSRegularExpression's regularExpressionWithPattern:("(?<!\\S)" & (escapedMarker as text) & "(?=\\s|$)") options:0 |error|:(missing value)
    set found to expression's firstMatchInString:valueString options:0 range:{0, valueString's |length|()}
    if found is missing value then return theText
    return (valueString's stringByReplacingCharactersInRange:(found's range()) withString:" ") as text
end removePattern

on trimText(theText)
    set valueString to current application's NSString's stringWithString:theText
    set valueString to valueString's stringByReplacingOccurrencesOfString:"\\s+" withString:" " options:(current application's NSRegularExpressionSearch) range:{0, valueString's |length|()}
    return (valueString's stringByTrimmingCharactersInSet:(current application's NSCharacterSet's whitespaceAndNewlineCharacterSet())) as text
end trimText
