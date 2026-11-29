// Firebase Authentication error codes, as plain sentences in the prototype's wording (auth.py).

import 'package:firebase_auth/firebase_auth.dart';

const invalidEmail = 'Enter an email address like name@example.com.';
const weakPassword = 'Choose a stronger password. Use at least 8 characters, with a letter and a number.';
const emailTaken = 'An account with this email already exists.';
const noMatch = "That email and password don't match an account. Check them and try again.";
const tooManyTries = 'Too many tries. Wait a few minutes, then try again.';
const offline = "Couldn't reach the server. Check your connection and try again.";
const somethingWrong = "That didn't work. Try again in a moment.";

final _email = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

String? checkEmail(String email) => _email.hasMatch(email.trim()) ? null : invalidEmail;

/// At least 8 characters, with a letter and a number (the prototype's rule).
String? checkNewPassword(String password) =>
    password.length >= 8 && RegExp(r'[A-Za-z]').hasMatch(password) && RegExp(r'\d').hasMatch(password)
    ? null
    : weakPassword;

String messageFor(FirebaseAuthException error) => switch (error.code) {
  'invalid-email' => invalidEmail,
  'weak-password' || 'password-does-not-meet-requirements' => weakPassword,
  'email-already-in-use' => emailTaken,
  'invalid-credential' || 'wrong-password' || 'user-not-found' || 'user-disabled' => noMatch,
  'too-many-requests' => tooManyTries,
  'network-request-failed' => offline,
  _ => somethingWrong,
};
