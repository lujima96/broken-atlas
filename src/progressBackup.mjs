// Shared validation for browser exports and the local progress file.
const backupFormat = 'broken-atlas-progress';
const isMap = (value) => Boolean(value) && typeof value === 'object' && !Array.isArray(value);
const nonnegative = (value) => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const isText = (value) => typeof value === 'string';
const flag = (value) => typeof value === 'boolean';
const mapOf = (value, check) => isMap(value) && Object.entries(value).every(([key, item]) => !['__proto__', 'constructor', 'prototype'].includes(key) && check(item));
const optionalFields = (value, checks) => Object.entries(checks).every(([key, check]) => value[key] === undefined || check(value[key]));
const listOf = (check) => (value) => Array.isArray(value) && value.every(check);
const integer = (value) => nonnegative(value) && Number.isInteger(value);
const answers = listOf(value => value === null || integer(value));
const phaseMap = (check) => (value) => isMap(value) &&
    Object.entries(value).every(([key, item]) => ['practice', 'transfer'].includes(key) && check(item));
const filesMap = (value) => mapOf(value, isText) && Object.keys(value).every(path => !path.startsWith('/') && !/^[a-z]:/i.test(path) && !path.includes('\\') && !path.includes('\0') &&
    path.split('/').every(part => part !== '' && part !== '.' && part !== '..'));
const assessmentAttempt = (value) => isMap(value) && integer(value.variant) && nonnegative(value.at) &&
    answers(value.answers) && integer(value.score) && ['passed', 'failed', 'abandoned'].includes(value.result);
const codingAttempt = (value) => isMap(value) && nonnegative(value.at) &&
    ['practice', 'transfer'].includes(value.phase) && ['run', 'test'].includes(value.mode) &&
    integer(value.passed) && integer(value.total) && nonnegative(value.duration) && ['finished', 'error'].includes(value.result);
const questRecord = (value) => isMap(value) && optionalFields(value, {
    code: phaseMap(isText), backup: phaseMap(isText), files: phaseMap(filesMap),
    fileBackups: phaseMap(filesMap), activeFile: phaseMap(isText), reflection: phaseMap(isText),
    phase: value => ['practice', 'transfer'].includes(value), hints: integer, solutionSeen: flag,
    prediction: flag, completedAt: nonnegative, assisted: flag, independentAt: nonnegative,
    attempts: listOf(codingAttempt), delveRound: integer, reviewedAt: nonnegative,
});
const learningRecord = value => isMap(value) && optionalFields(value, {
    code: isText, answers, startedAt: nonnegative, walkthrough: listOf(isText), helpUsed: flag, solutionSeen: flag,
    checks: item => isMap(item) && isText(item.code) && integer(item.passed) && integer(item.total) && item.passed <= item.total && nonnegative(item.at),
    attempts: listOf(item => isMap(item) && nonnegative(item.at) && integer(item.score) && integer(item.total) && item.score <= item.total),
    nextDueAt: nonnegative, streak: integer,
    evidence: item => isMap(item) && isText(item.code) && nonnegative(item.at) && nonnegative(item.startedAt) && item.startedAt <= item.at &&
        listOf(isText)(item.walkthrough) && item.walkthrough.length === 3 && item.walkthrough.every(text => text.trim()) && flag(item.helpUsed) &&
        integer(item.passed) && integer(item.total) && item.total > 0 && item.passed === item.total,
});
export function progressBackup(progress, exportedAt = Date.now()) {
    return JSON.stringify({ format: backupFormat, version: 1, exportedAt, progress: { ...progress, activeTest: undefined } });
}
/** Reads an exported backup. Throws on anything that is not one, so a bad file never replaces progress. */
export function readProgressBackup(text) {
    const data = JSON.parse(text);
    const progress = isMap(data) && data.format === backupFormat && data.version === 1 ? data.progress : undefined;
    if (!isMap(progress) || typeof progress.active !== 'string' || !['founder', 'beginner'].includes(progress.track) ||
        !mapOf(progress.records, questRecord) || !mapOf(progress.notes, isText) ||
        !mapOf(progress.readings, value => isMap(value) && nonnegative(value.position) && optionalFields(value, { finished: flag })) ||
        !mapOf(progress.assessments, value => isMap(value) && listOf(assessmentAttempt)(value.attempts) && optionalFields(value, {
            passed: assessmentAttempt, nextVariant: integer,
            draft: value => isMap(value) && integer(value.variant) && answers(value.answers),
        })) ||
        !optionalFields(progress, {
            learning: value => mapOf(value, learningRecord),
            settings: value => isMap(value) && optionalFields(value, {
                contrast: flag, reducedMotion: flag,
                fontSize: value => nonnegative(value) && value >= 10 && value <= 32,
                readingSize: value => nonnegative(value) && value >= 12 && value <= 32,
            }),
            savedAt: nonnegative, retainedChapterAccess: listOf(isText), independentBuildsEnabled: value => value === true,
        })) {
        throw new Error('This file is not a Broken Atlas progress backup.');
    }
    const exportedAt = isMap(data) && typeof data.exportedAt === 'number' ? data.exportedAt : undefined;
    return { progress: { ...progress, activeTest: undefined }, exportedAt };
}
