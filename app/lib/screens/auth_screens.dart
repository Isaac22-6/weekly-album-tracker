// Sign in, sign up and password reset (US1), through Firebase Authentication.
// Firebase sends the reset email and hosts the page where the new password is chosen.

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../auth_messages.dart';
import '../services.dart';
import '../theme.dart';
import '../week.dart';
import '../widgets/common.dart';
import '../widgets/frame.dart';
import '../widgets/week_widgets.dart';

/// The week on the left, the form in a panel on the right (stacked on narrow screens).
class _AuthPage extends StatelessWidget {
  const _AuthPage({required this.title, required this.form});

  final String title;
  final Widget form;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final today = context.services.today();
    final days = weekOf(today);
    final width = MediaQuery.sizeOf(context).width;
    final week = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        WeekRange(days),
        WeekStrip(days: days, today: today),
        Padding(
          padding: const EdgeInsets.only(top: 28),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 36 * 11),
            child: Text(
              'Every album, EP and mixtape out this week, in every genre. '
              'Pick something outside your usual rotation and save it for later.',
              style: body(19, height: 1.5, color: p.ink),
            ),
          ),
        ),
      ],
    );
    final panel = Panel(child: form);
    return PageFrame(
      title: title,
      child: width < 60 * rem
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                week,
                const SizedBox(height: 40),
                ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 32 * rem),
                  child: panel,
                ),
              ],
            )
          : Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(flex: 7, child: week),
                SizedBox(width: (width * 0.05).clamp(32.0, 72.0)),
                Expanded(
                  flex: 4,
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(minWidth: 19 * rem),
                    child: panel,
                  ),
                ),
              ],
            ),
    );
  }
}

TextStyle _panelHeading(BuildContext context) => body(26, weight: 700, height: 1.15, color: context.palette.ink);

Widget _switchLine(BuildContext context, String lead, String link, String route) {
  final p = context.palette;
  return Padding(
    padding: const EdgeInsets.only(top: 24),
    child: Wrap(
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        if (lead.isNotEmpty) Text('$lead ', style: body(15, color: p.inkSoft)),
        TextLink(
          link,
          route: route,
          style: body(15, weight: 600, color: p.link),
        ),
      ],
    ),
  );
}

/// The password box, with Show / Hide at its right end.
class _PasswordField extends StatefulWidget {
  const _PasswordField({
    required this.controller,
    required this.newPassword,
    this.labelTrailing,
    this.hint,
    this.onSubmitted,
  });

  final TextEditingController controller;
  final bool newPassword;
  final Widget? labelTrailing;
  final String? hint;
  final ValueChanged<String>? onSubmitted;

  @override
  State<_PasswordField> createState() => _PasswordFieldState();
}

class _PasswordFieldState extends State<_PasswordField> {
  bool _shown = false;
  final _focus = FocusNode();

  @override
  void dispose() {
    _focus.dispose();
    super.dispose();
  }

  // On the web, switching a focused field between hidden and plain text breaks
  // Flutter's text input, and typing stops working. So let go of the input first,
  // switch, and take it back on the next frame. Taking focus back selects all the
  // text, which the next key would replace, so put the cursor back where it was.
  void _toggle() {
    final wasFocused = _focus.hasFocus;
    final selection = widget.controller.selection;
    if (wasFocused) _focus.unfocus();
    setState(() => _shown = !_shown);
    if (wasFocused) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        _focus.requestFocus();
        Future.microtask(() {
          if (mounted && selection.isValid) widget.controller.selection = selection;
        });
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return LabeledField(
      label: 'Password',
      controller: widget.controller,
      focusNode: _focus,
      obscure: !_shown,
      hint: widget.hint,
      labelTrailing: widget.labelTrailing,
      onSubmitted: widget.onSubmitted,
      autofillHints: [widget.newPassword ? AutofillHints.newPassword : AutofillHints.password],
      suffix: Padding(
        padding: const EdgeInsets.only(right: 4),
        child: Semantics(
          button: true,
          toggled: _shown,
          label: 'Show password',
          excludeSemantics: true,
          child: TextButton(
            onPressed: _toggle,
            style: TextButton.styleFrom(
              shape: const StadiumBorder(),
              minimumSize: const Size(64, 40),
              foregroundColor: _shown ? p.ink : p.link,
              textStyle: body(15, weight: 650, height: 1),
            ),
            child: Text(_shown ? 'Hide' : 'Show'),
          ),
        ),
      ),
    );
  }
}

class SignInScreen extends StatefulWidget {
  const SignInScreen({super.key, this.notice});

  final String? notice;

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
  final _email = TextEditingController(), _password = TextEditingController();
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final email = _email.text.trim();
    if (checkEmail(email) != null || _password.text.isEmpty) {
      setState(() => _error = noMatch);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.services.auth.signInWithEmailAndPassword(email: email, password: _password.text);
      if (mounted) context.go('/releases');
    } on FirebaseAuthException catch (e) {
      setState(() => _error = messageFor(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return _AuthPage(
      title: 'Sign in',
      form: AutofillGroup(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Heading('Sign in', style: _panelHeading(context), padding: const EdgeInsets.only(bottom: 24)),
            if (widget.notice != null && _error == null) Notice(widget.notice!),
            if (_error != null) Notice(_error!, kind: NoticeKind.error),
            LabeledField(
              label: 'Email',
              controller: _email,
              keyboardType: TextInputType.emailAddress,
              autofillHints: const [AutofillHints.email],
              autofocus: true,
            ),
            _PasswordField(
              controller: _password,
              newPassword: false,
              onSubmitted: (_) => _submit(),
              labelTrailing: TextLink(
                'Forgot your password?',
                route: '/forgot',
                style: body(14, weight: 550, color: p.link),
              ),
            ),
            PrimaryButton('Sign in', onPressed: _submit, busy: _busy),
            _switchLine(context, 'New here?', 'Create an account', '/signup'),
          ],
        ),
      ),
    );
  }
}

class SignUpScreen extends StatefulWidget {
  const SignUpScreen({super.key});

  @override
  State<SignUpScreen> createState() => _SignUpScreenState();
}

class _SignUpScreenState extends State<SignUpScreen> {
  final _email = TextEditingController(), _password = TextEditingController();
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final email = _email.text.trim();
    final problem = checkEmail(email) ?? checkNewPassword(_password.text);
    if (problem != null) {
      setState(() => _error = problem);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.services.auth.createUserWithEmailAndPassword(email: email, password: _password.text);
      if (mounted) context.go('/releases');
    } on FirebaseAuthException catch (e) {
      setState(() => _error = messageFor(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return _AuthPage(
      title: 'Create an account',
      form: AutofillGroup(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Heading('Create an account', style: _panelHeading(context), padding: const EdgeInsets.only(bottom: 24)),
            if (_error != null) Notice(_error!, kind: NoticeKind.error),
            LabeledField(
              label: 'Email',
              controller: _email,
              keyboardType: TextInputType.emailAddress,
              autofillHints: const [AutofillHints.email],
              autofocus: true,
            ),
            _PasswordField(
              controller: _password,
              newPassword: true,
              hint: 'At least 8 characters, with a number and a special character such as ! or #.',
              onSubmitted: (_) => _submit(),
            ),
            PrimaryButton('Create account', onPressed: _submit, busy: _busy),
            _switchLine(context, 'Already have an account?', 'Sign in', '/signin'),
          ],
        ),
      ),
    );
  }
}

class ForgotScreen extends StatefulWidget {
  const ForgotScreen({super.key, this.email});

  final String? email;

  @override
  State<ForgotScreen> createState() => _ForgotScreenState();
}

class _ForgotScreenState extends State<ForgotScreen> {
  late final _email = TextEditingController(text: widget.email);
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final email = _email.text.trim();
    final problem = checkEmail(email);
    if (problem != null) {
      setState(() => _error = problem);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.services.auth.sendPasswordResetEmail(email: email);
    } on FirebaseAuthException catch (e) {
      // With email enumeration protection on, an unknown address isn't an error, and must not look like one.
      if (e.code != 'user-not-found') {
        setState(() {
          _error = messageFor(e);
          _busy = false;
        });
        return;
      }
    }
    if (mounted) context.go(Uri(path: '/forgot/sent', queryParameters: {'email': email}).toString());
  }

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return _AuthPage(
      title: 'Reset your password',
      form: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Heading('Reset your password', style: _panelHeading(context), padding: const EdgeInsets.only(bottom: 12)),
          Padding(
            padding: const EdgeInsets.only(bottom: 24),
            child: Text(
              "Enter the email you signed up with and we'll send you a link to choose a new password.",
              style: body(17, color: p.inkSoft),
            ),
          ),
          if (_error != null) Notice(_error!, kind: NoticeKind.error),
          LabeledField(
            label: 'Email',
            controller: _email,
            keyboardType: TextInputType.emailAddress,
            autofillHints: const [AutofillHints.email],
            autofocus: true,
            onSubmitted: (_) => _submit(),
          ),
          PrimaryButton('Send reset link', onPressed: _submit, busy: _busy),
          _switchLine(context, 'Remembered it?', 'Sign in', '/signin'),
        ],
      ),
    );
  }
}

class ForgotSentScreen extends StatelessWidget {
  const ForgotSentScreen({super.key, required this.email});

  final String email;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return _AuthPage(
      title: 'Check your email',
      form: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Heading('Check your email', style: _panelHeading(context), padding: const EdgeInsets.only(bottom: 12)),
          Text.rich(
            TextSpan(
              children: [
                const TextSpan(text: 'If '),
                TextSpan(
                  text: email,
                  style: body(17, weight: 650, color: p.ink),
                ),
                const TextSpan(
                  text: " has an account, we've sent it a link to reset the password. The link works once.",
                ),
              ],
            ),
            style: body(17, color: p.inkSoft),
          ),
          const SizedBox(height: 16),
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text('No email? Check your spam folder, or ', style: body(17, color: p.inkSoft)),
              TextLink(
                'send another link',
                route: Uri(path: '/forgot', queryParameters: {'email': email}).toString(),
              ),
              Text('.', style: body(17, color: p.inkSoft)),
            ],
          ),
          _switchLine(context, '', 'Back to sign in', '/signin'),
        ],
      ),
    );
  }
}
