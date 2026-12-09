
class LogAnalyzer {
    constructor() {
        this.dropArea = document.getElementById('drop-area');
        this.fileInput = document.getElementById('file-input');
        this.fileList = document.getElementById('file-list');
        this.sendButton = document.getElementById('send-button');
        this.message = document.getElementById('message');

        this.tableSection = document.getElementById('table-section');
        this.tableBody = document.getElementById('table-body');
        this.resultCount = document.getElementById('result-count');

        this.filterType = document.getElementById('filter-type');
        this.filterInput = document.getElementById('filter-input');
        this.clearFilter = document.getElementById('clear-filter');

        this.files = [];
        this.records = [];

        this.init();
    }

    init() {
        this.bindEvents();
    }

    bindEvents() {
        // Abrir seletor de arquivos

        this.dropArea.addEventListener('click', () => {
            this.fileInput.click();
        });

        // Receber arquivos selecionados

        this.fileInput.addEventListener('change', (event) => {
            this.addFiles(event.target.files);

            // Permite selecionar novamente o mesmo arquivo
            this.fileInput.value = '';
        });

        // Eventos de arrastar e soltar

        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(event => {
            this.dropArea.addEventListener(event, (e) => {
                e.preventDefault();
                e.stopPropagation();
            });
        });

        ['dragenter', 'dragover'].forEach(event => {
            this.dropArea.addEventListener(event, () => {
                this.dropArea.classList.add('active');
            });
        });

        ['dragleave', 'drop'].forEach(event => {
            this.dropArea.addEventListener(event, () => {
                this.dropArea.classList.remove('active');
            });
        });

        this.dropArea.addEventListener('drop', (event) => {
            this.addFiles(event.dataTransfer.files);
        });

        // Enviar arquivos

        this.sendButton.addEventListener('click', () => {
            this.sendFiles();
        });

        // Filtros

        this.filterType.addEventListener('change', () => {
            this.applyFilter();
        });

        this.filterInput.addEventListener('input', () => {
            this.applyFilter();
        });

        this.clearFilter.addEventListener('click', () => {
            this.filterType.value = 'todos';
            this.filterInput.value = '';

            this.applyFilter();
        });

        // Remover arquivo da lista

        this.fileList.addEventListener('click', (event) => {
            const button = event.target.closest('.remove-file');

            if (!button) {
                return;
            }

            const index = Number(button.dataset.index);

            this.files.splice(index, 1);
            this.renderFiles();
        });
    }

    // Adicionar arquivos à lista

    addFiles(files) {
        Array.from(files).forEach(file => {
            const validExtension = /\.(txt|log)$/i.test(file.name);

            if (!validExtension) {
                return;
            }

            const alreadyAdded = this.files.some(existingFile =>
                existingFile.name === file.name &&
                existingFile.size === file.size &&
                existingFile.lastModified === file.lastModified
            );

            if (!alreadyAdded) {
                this.files.push(file);
            }
        });

        this.renderFiles();
    }

    // Exibir arquivos selecionados

    renderFiles() {
        this.fileList.innerHTML = '';

        this.files.forEach((file, index) => {
            const div = document.createElement('div');
            div.classList.add('file');

            const info = document.createElement('span');
            info.textContent = `${file.name} (${this.formatSize(file.size)})`;

            const removeButton = document.createElement('button');
            removeButton.classList.add('remove-file');
            removeButton.textContent = 'Remover';
            removeButton.type = 'button';
            removeButton.dataset.index = index;

            div.appendChild(info);
            div.appendChild(removeButton);

            this.fileList.appendChild(div);
        });

        this.sendButton.disabled = this.files.length === 0;
    }

    // Enviar todos os arquivos juntos

    async sendFiles() {
        if (this.files.length === 0) {
            return;
        }

        const formData = new FormData();

        this.files.forEach(file => {
            formData.append('arquivos', file);
        });

        this.sendButton.disabled = true;
        this.sendButton.textContent = 'Processando...';

        this.message.textContent = 'Enviando arquivos para análise...';
        this.message.style.color = '#555';

        try {
            const response = await fetch('/api/analisar-log', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`Erro HTTP: ${response.status}`);
            }

            const result = await response.json();

            this.records = result.registros ?? result;

            if (!Array.isArray(this.records)) {
                throw new Error('Formato de resposta inválido.');
            }

            this.tableSection.style.display = 'block';

            this.filterType.value = 'todos';
            this.filterInput.value = '';

            this.applyFilter();

            this.message.textContent =
                `${this.files.length} arquivo(s) analisado(s) com sucesso.`;

            this.message.style.color = 'green';

        } catch (error) {
            console.error('Erro na análise:', error);

            this.message.textContent =
                'Não foi possível analisar os arquivos. Verifique o backend.';

            this.message.style.color = 'red';

        } finally {
            this.sendButton.disabled = this.files.length === 0;
            this.sendButton.textContent = 'Enviar para análise';
        }
    }

    // Aplicar filtro de pesquisa

    applyFilter() {
        const type = this.filterType.value;
        const term = this.normalize(this.filterInput.value);

        const filteredRecords = this.records.filter(record => {
            if (!term) {
                return true;
            }

            if (type === 'todos') {
                return Object.values(record).some(value =>
                    this.normalize(value).includes(term)
                );
            }

            let value = '';

            switch (type) {
                case 'nome':
                    value = record.nome ?? '';
                    break;

                case 'data':
                    value = record.data ?? record.horario ?? '';
                    break;

                case 'cpf':
                    value = record.cpf ?? '';
                    break;

                case 'cnpj':
                    value = record.cnpj ?? '';
                    break;
            }

            return this.normalize(value).includes(term);
        });

        this.renderTable(filteredRecords);

        this.resultCount.textContent =
            `${filteredRecords.length} de ${this.records.length} registros encontrados`;
    }

    // Normalizar texto para facilitar a pesquisa

    normalize(value) {
        return String(value ?? '')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .toLowerCase()
            .replace(/[^a-z0-9]/g, '');
    }

    // Preencher tabela

    renderTable(records) {
        this.tableBody.innerHTML = '';

        if (records.length === 0) {
            const row = document.createElement('tr');
            const cell = document.createElement('td');

            cell.colSpan = 5;
            cell.classList.add('empty-message');
            cell.textContent = 'Nenhum registro encontrado.';

            row.appendChild(cell);
            this.tableBody.appendChild(row);

            return;
        }

        records.forEach(record => {
            const row = document.createElement('tr');

            const values = [
                record.horario,
                record.valor,
                record.situacao,
                record.referencia,
                record.diagnostico
            ];

            values.forEach((value, index) => {
                const cell = document.createElement('td');

                cell.textContent = value ?? 'Não identificado';

                if (index === 2) {
                    if (/sucesso|success|aprovado/i.test(cell.textContent)) {
                        cell.classList.add('success');
                    }

                    if (/erro|falha|fail/i.test(cell.textContent)) {
                        cell.classList.add('error');
                    }
                }

                row.appendChild(cell);
            });

            this.tableBody.appendChild(row);
        });
    }

    // Converter tamanho do arquivo

    formatSize(bytes) {
        if (bytes < 1024) {
            return `${bytes} bytes`;
        }

        if (bytes < 1024 * 1024) {
            return `${(bytes / 1024).toFixed(2)} KB`;
        }

        return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
    }
}

new LogAnalyzer();
