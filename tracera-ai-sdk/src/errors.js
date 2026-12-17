"use strict";

class TraceraError extends Error {
  constructor(message, options = {}) {
    super(message, options);
    this.name = new.target.name;
  }
}

class TraceraAPIError extends TraceraError {
  constructor(message, { status, details, ...options } = {}) {
    super(message, options);
    this.status = status;
    this.details = details;
  }
}

class TraceraNetworkError extends TraceraError {}

class TraceraTimeoutError extends TraceraError {}

class TraceraValidationError extends TraceraError {}

module.exports = {
  TraceraAPIError,
  TraceraError,
  TraceraNetworkError,
  TraceraTimeoutError,
  TraceraValidationError,
};
