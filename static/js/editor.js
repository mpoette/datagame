/**
 * editor.js — Initialisation CodeMirror + soumission AJAX du code.
 * Aucune dépendance externe (0 CDN).
 */

(function () {
  'use strict';

  // ─── Initialisation de l'éditeur CodeMirror ───────────────────────────────

  const editorTextarea = document.getElementById('code-editor');
  if (!editorTextarea) return;

  const editor = CodeMirror.fromTextArea(editorTextarea, {
    mode: 'python',
    theme: 'dracula',
    lineNumbers: true,
    indentUnit: 4,
    smartIndent: true,
    matchBrackets: true,
    autoCloseBrackets: true,
    lineWrapping: true,
    viewportMargin: Infinity,
    extraKeys: {
      'Ctrl-Enter': submitCode,
      'Cmd-Enter': submitCode,
      'Tab': function (cm) {
        cm.replaceSelection('    ');
      },
    },
  });

  // Hauteur fixe + refresh forcé après que le DOM soit prêt
  editor.setSize('100%', 360);
  setTimeout(function () { editor.refresh(); }, 50);

  // ─── Éditeur de solution (lecture seule) ──────────────────────────────────

  let solutionEditor = null;
  const solutionTextarea = document.getElementById('solution-editor');
  if (solutionTextarea) {
    solutionEditor = CodeMirror.fromTextArea(solutionTextarea, {
      mode: 'python',
      theme: 'dracula',
      lineNumbers: true,
      readOnly: true,
      lineWrapping: false,
    });
    solutionEditor.setSize(null, 280);
  }

  // ─── Bouton "Exécuter" ────────────────────────────────────────────────────

  const runBtn = document.getElementById('run-btn');
  if (runBtn && window.IS_AUTHENTICATED) {
    runBtn.addEventListener('click', submitCode);
  }

  // ─── Boutons "Indice" ─────────────────────────────────────────────────────

  document.querySelectorAll('.hint-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const slug = btn.dataset.slug;
      const order = btn.dataset.order;
      fetch('/exercises/' + slug + '/hint/' + order + '/', {
        headers: { 'X-CSRFToken': window.CSRF_TOKEN },
      })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          const display = document.getElementById('hint-display');
          display.classList.remove('d-none');
          display.innerHTML =
            '<strong>Indice ' + data.order + ' :</strong> ' + data.text;
          btn.disabled = true;
          btn.classList.add('opacity-50');
        })
        .catch(function () {
          showError('Impossible de charger l\'indice.');
        });
    });
  });

  // ─── Bouton "Révéler la solution" ─────────────────────────────────────────

  const revealBtn = document.getElementById('reveal-solution-btn');
  if (revealBtn) {
    revealBtn.addEventListener('click', function () {
      if (!confirm('Révéler la solution ? Cela sera noté dans votre progression.')) return;
      const slug = revealBtn.dataset.slug;
      fetch('/exercises/' + slug + '/solution/', {
        headers: { 'X-CSRFToken': window.CSRF_TOKEN },
      })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          const panel = document.getElementById('solution-panel');
          panel.classList.remove('d-none');
          if (solutionEditor) {
            solutionEditor.setValue(data.solution_code);
            document.getElementById('solution-editor').classList.remove('d-none');
          }
          revealBtn.disabled = true;
          revealBtn.textContent = 'Solution révélée';
        })
        .catch(function () {
          showError('Impossible de charger la solution.');
        });
    });
  }

  // ─── Soumission du code ───────────────────────────────────────────────────

  function submitCode() {
    if (!window.IS_AUTHENTICATED) {
      window.location.href = '/accounts/login/';
      return;
    }

    const code = editor.getValue();
    if (!code.trim()) return;

    setLoadingState(true);

    fetch('/api/execute/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': window.CSRF_TOKEN,
      },
      body: JSON.stringify({
        code: code,
        exercise_slug: window.EXERCISE_SLUG,
      }),
    })
      .then(function (r) {
        if (r.status === 429) {
          throw new Error('Trop de requêtes. Attendez une minute avant de réessayer.');
        }
        if (!r.ok) throw new Error('Erreur serveur (' + r.status + ')');
        return r.json();
      })
      .then(renderResults)
      .catch(function (err) {
        setLoadingState(false);
        showError(err.message || 'Erreur de connexion.');
      });
  }

  // ─── Rendu des résultats ──────────────────────────────────────────────────

  function renderResults(data) {
    setLoadingState(false);

    const placeholder = document.getElementById('results-placeholder');
    const content = document.getElementById('results-content');
    placeholder.classList.add('d-none');
    content.classList.remove('d-none');

    // Score et temps
    const scoreDisplay = document.getElementById('score-display');
    if (data.error === 'timeout') {
      scoreDisplay.innerHTML = '<span class="text-danger"><i class="bi bi-clock me-1"></i>Délai dépassé</span>';
    } else if (data.error === 'safety_violation') {
      scoreDisplay.innerHTML = '<span class="text-danger"><i class="bi bi-shield-x me-1"></i>Code non autorisé</span>';
    } else {
      const passIcon = data.passed ? '✓' : '✗';
      const passClass = data.passed ? 'text-success' : 'text-danger';
      scoreDisplay.innerHTML =
        '<span class="' + passClass + ' fw-bold me-2">' + passIcon + ' ' +
        (data.passed ? 'Réussi' : 'Échec') + '</span>' +
        '<span class="text-muted">' + (data.score || 0) + ' pts &nbsp;·&nbsp; ' +
        (data.execution_time ? data.execution_time.toFixed(2) + 's' : '') + '</span>';
    }

    // Violations de sécurité
    if (data.error === 'safety_violation' && data.violations) {
      const errorSection = document.getElementById('error-section');
      errorSection.classList.remove('d-none');
      document.getElementById('error-content').textContent =
        'Code refusé :\n' + data.violations.join('\n');
      document.getElementById('test-results-list').innerHTML = '';
      document.getElementById('stdout-section').classList.add('d-none');
      return;
    }

    // Timeout
    if (data.error === 'timeout') {
      const errorSection = document.getElementById('error-section');
      errorSection.classList.remove('d-none');
      document.getElementById('error-content').textContent =
        'Le délai d\'exécution a été dépassé. Vérifiez qu\'il n\'y a pas de boucle infinie.';
      document.getElementById('test-results-list').innerHTML = '';
      document.getElementById('stdout-section').classList.add('d-none');
      return;
    }

    // Erreur runtime
    const errorSection = document.getElementById('error-section');
    if (data.error === 'runtime_error' || (data.stderr && data.stderr.trim())) {
      errorSection.classList.remove('d-none');
      document.getElementById('error-content').textContent =
        data.stderr || 'Erreur lors de l\'exécution.';
    } else {
      errorSection.classList.add('d-none');
    }

    // Résultats des tests
    const testList = document.getElementById('test-results-list');
    testList.innerHTML = '';
    if (data.test_results && data.test_results.length > 0) {
      data.test_results.forEach(function (tc) {
        const li = document.createElement('li');
        li.className = 'list-group-item px-0 py-2 d-flex align-items-start';
        const icon = tc.passed
          ? '<i class="bi bi-check-circle-fill text-success me-2 mt-1 flex-shrink-0"></i>'
          : '<i class="bi bi-x-circle-fill text-danger me-2 mt-1 flex-shrink-0"></i>';
        li.innerHTML = icon +
          '<div>' +
          '<code class="small ' + (tc.passed ? 'text-success' : 'text-danger') + '">' +
          escapeHtml(tc.name) + '</code>' +
          (tc.message ? '<div class="small text-muted mt-1">' + escapeHtml(tc.message) + '</div>' : '') +
          '</div>';
        testList.appendChild(li);

        // Mettre à jour les indicateurs dans le panneau gauche
        const indicator = document.getElementById('test-' + tc.name);
        if (indicator) {
          const span = indicator.querySelector('.test-indicator');
          if (tc.passed) {
            span.innerHTML = '<i class="bi bi-check-circle-fill text-success"></i>';
          } else {
            span.innerHTML = '<i class="bi bi-x-circle-fill text-danger"></i>';
          }
        }
      });
    }

    // Stdout
    const stdoutSection = document.getElementById('stdout-section');
    if (data.stdout && data.stdout.trim()) {
      stdoutSection.classList.remove('d-none');
      document.getElementById('stdout-content').textContent = data.stdout;
    } else {
      stdoutSection.classList.add('d-none');
    }

    // Succès : animation
    if (data.passed) {
      runBtn.classList.add('btn-success');
      runBtn.classList.remove('btn-outline-success');
      setTimeout(function () {
        runBtn.classList.remove('btn-success');
        runBtn.classList.add('btn-success');
      }, 2000);
    }
  }

  // ─── Utilitaires ──────────────────────────────────────────────────────────

  function setLoadingState(loading) {
    const loading_el = document.getElementById('results-loading');
    const content = document.getElementById('results-content');
    const placeholder = document.getElementById('results-placeholder');

    if (loading) {
      placeholder.classList.add('d-none');
      content.classList.add('d-none');
      loading_el.classList.remove('d-none');
      if (runBtn) {
        runBtn.disabled = true;
        runBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Exécution...';
      }
    } else {
      loading_el.classList.add('d-none');
      if (runBtn) {
        runBtn.disabled = false;
        runBtn.innerHTML = '<i class="bi bi-play-fill me-1"></i>Exécuter <kbd class="ms-1 small opacity-75">Ctrl+↵</kbd>';
      }
    }
  }

  function showError(msg) {
    const content = document.getElementById('results-content');
    const placeholder = document.getElementById('results-placeholder');
    placeholder.classList.add('d-none');
    content.classList.remove('d-none');
    document.getElementById('error-section').classList.remove('d-none');
    document.getElementById('error-content').textContent = msg;
  }

  function escapeHtml(str) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
  }

})();
