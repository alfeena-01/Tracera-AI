"use strict";

const TraceraAI = require("./client");
const errors = require("./errors");

Object.assign(TraceraAI, errors);

module.exports = TraceraAI;
