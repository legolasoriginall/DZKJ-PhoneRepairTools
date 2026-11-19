(() => {
    const id = window.DEVICE_ID;
    if (id) {
        fetch(`/api/devices/${id}/cad`).then(r => {
            if (!r.ok) throw Error('Locked or unavailable');
            return r.json()
        }).then(data => {
            window.cadData = data;
            const canvas = document.getElementById('board-canvas');
            if (!canvas) return;
            let renderer = new BoardRenderer(canvas);
            window.boardRenderer = renderer;
            renderer.setData(data);
            const list = document.getElementById('component-list');
            data.components.forEach(c => {
                let el = document.createElement('div');
                el.className = 'component-item';
                el.textContent = `${c.ref_des} · ${c.name || ''} ${c.ic_code || ''}`;
                el.onclick = () => {
                    renderer.selected = c.ref_des;
                    renderer.draw();
                    show(c)
                };
                list.append(el)
            });
            data.repair_cases.forEach(c => {
                let el = document.createElement('div');
                el.className = 'case-item';
                el.textContent = c.title_en || c.title_fa;
                el.onclick = () => {
                    renderer.selected = (c.highlight_refs || [])[0];
                    renderer.draw();
                    show(c)
                };
                document.getElementById('case-list').append(el)
            });

            function show(c) {
                document.getElementById('inspector').textContent = JSON.stringify(c, null, 2);
                let n = data.tech_notes.find(x => x.ref_des === c.ref_des);
                if (n) document.getElementById('tech-note').value = n.note_text
            }
            document.addEventListener('cad-select', e => show(e.detail));
            document.getElementById('save-note')?.addEventListener('click', () => apiFetch('/api/notes', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    device_id: id,
                    ref_des: renderer.selected || 'general',
                    note_text: document.getElementById('tech-note').value
                })
            }));
            // --- NEW: Smart Diagnosis Logic ---
            document.getElementById('smart-diagnose-btn')?.addEventListener('click', () => {
                const symptoms = document.getElementById('tech-note').value;
                const resultsContainer = document.getElementById('diagnose-results');
                if (!symptoms) {
                    resultsContainer.innerHTML = '<p style="color: #ffc107;">Please describe the fault symptoms in the text area first.</p>';
                    return;
                }
                resultsContainer.innerHTML = '<p><i>Diagnosing based on symptoms...</i></p>';
                apiFetch(`/api/diagnose`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({
                            device_id: id,
                            symptoms: symptoms
                        })
                    }).then(r => r.json())
                    .then(cases => {
                        resultsContainer.innerHTML = '';
                        if (cases.length === 0) {
                            resultsContainer.innerHTML = '<p>No similar cases found.</p>';
                        } else {
                            cases.forEach(c => {
                                const card = document.createElement('div');
                                card.className = 'diagnose-card';
                                card.innerHTML = `
                                    <h4>${c.title_en || c.title_fa}</h4>
                                    <p>${c.snippet}</p>
                                    <a href="/workbench/${id}?focus=${(c.highlight_refs || [])[0] || ''}" class="button-small">View Case</a>
                                `;
                                // Clicking the card title or body will focus on the component
                                card.onclick = (e) => {
                                    if(e.target.tagName !== 'A'){
                                       const ref = (c.highlight_refs || [])[0];
                                       if(ref) {
                                           renderer.selected = ref;
                                           renderer.fit(); // Also fits the view to the component
                                           show(c);
                                       }
                                    }
                                };
                                resultsContainer.appendChild(card);
                            });
                        }
                    }).catch(error => {
                        console.error('Diagnosis API error:', error);
                        resultsContainer.innerHTML = `<p style="color: #dc3545;">Error fetching diagnosis. See console for details.</p>`;
                    });
            });
            // --- END: Smart Diagnosis Logic ---
            document.getElementById('fit')?.addEventListener('click', () => renderer.fit());
            document.getElementById('rotate')?.addEventListener('click', () => {
                renderer.rotation = (renderer.rotation + 90) % 360;
                renderer.draw()
            });
            document.getElementById('mirror')?.addEventListener('click', () => {
                renderer.mirror = !renderer.mirror;
                renderer.draw()
            });
            document.getElementById('mask')?.addEventListener('change', e => {
                renderer.mask = e.target.value;
                renderer.draw()
            });
            document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => document.querySelector('.workbench').dataset.mode = b.dataset.mode);
            document.getElementById('board-filter')?.addEventListener('input', e => list.querySelectorAll('.component-item').forEach(x => x.hidden = !x.textContent.toLowerCase().includes(e.target.value.toLowerCase())));
            if (window.FOCUS) {
                let c = data.components.find(x => x.ref_des === window.FOCUS);
                if (c) show(c)
            }
        }).catch(console.error)
    }
    const search = document.getElementById('global-search');
    search?.addEventListener('input', () => fetch('/api/search?q=' + encodeURIComponent(search.value)).then(r => r.json()).then(d => {
        let el = document.getElementById('search-results');
        el.innerHTML = '';
        d.results.forEach(x => {
            let a = document.createElement('a');
            a.className = 'search-result';
            a.textContent = x.label;
            a.href = x.url || `/workbench/${x.id}?focus=${x.ref_des || ''}`;
            el.append(a)
        })
    }))
})();
