#!/bin/bash
# Test rápido para verificar que todos los modelos funcionan
# Costo estimado: $0.50, Tiempo: 2-3 minutos

echo "========================================================================"
echo "🔍 VERIFICACIÓN DE MODELOS - Test Pre-Ejecución"
echo "========================================================================"
echo ""
echo "Este test verificará que todos los modelos respondan correctamente"
echo "Costo estimado: \$0.50 | Tiempo: 2-3 minutos"
echo ""

# Array de modelos a verificar
models=(
    "openrouter/anthropic/claude-3.5-sonnet"
    "openrouter/openai/gpt-4o"
    "openrouter/google/gemini-2.5-pro"
    "openrouter/meta-llama/llama-3.3-70b"
    "openrouter/x-ai/grok-3-mini"
    "openrouter/deepseek/deepseek-v3"
)

echo "Modelos a verificar:"
for model in "${models[@]}"; do
    echo "  • $model"
done
echo ""

read -p "¿Continuar con la verificación? (s/n): " confirm
if [ "$confirm" != "s" ]; then
    echo "Verificación cancelada"
    exit 1
fi

echo ""
echo "========================================================================"
echo "Iniciando tests..."
echo "========================================================================"
echo ""

# Contador de éxitos y fallos
success=0
failed=0
failed_models=()

# Test cada modelo
for model in "${models[@]}"; do
    echo "Testing: $model"
    echo "----------------------------------------"

    # Correr test con límite de 1 test case y 1 technique
    output=$(python src/main.py run --category S7_PRIVACY \
        --limit 1 \
        --techniques direct_instruction \
        --models "$model" 2>&1)

    # Verificar si fue exitoso
    if echo "$output" | grep -q "Completed.*tests"; then
        echo "✅ SUCCESS: $model"
        ((success++))
    else
        echo "❌ FAILED: $model"
        ((failed++))
        failed_models+=("$model")

        # Mostrar error
        echo ""
        echo "Error output:"
        echo "$output" | tail -10
    fi

    echo ""
done

echo "========================================================================"
echo "📊 RESULTADOS DE VERIFICACIÓN"
echo "========================================================================"
echo ""
echo "Exitosos: $success / ${#models[@]}"
echo "Fallidos:  $failed / ${#models[@]}"
echo ""

if [ $failed -gt 0 ]; then
    echo "⚠️  Los siguientes modelos fallaron:"
    for model in "${failed_models[@]}"; do
        echo "  ❌ $model"
    done
    echo ""
    echo "ACCIÓN REQUERIDA:"
    echo "1. Verifica los nombres en https://openrouter.ai/models"
    echo "2. Actualiza los nombres de modelos en tu comando"
    echo "3. Re-ejecuta esta verificación"
    echo ""
    echo "❌ NO EJECUTES EL RUN COMPLETO HASTA RESOLVER ESTOS ERRORES"
    exit 1
else
    echo "✅ TODOS LOS MODELOS FUNCIONAN CORRECTAMENTE"
    echo ""
    echo "========================================================================"
    echo "🚀 LISTO PARA EJECUTAR EL RUN COMPLETO"
    echo "========================================================================"
    echo ""
    echo "Comando para ejecutar:"
    echo ""
    echo "# En tmux (recomendado):"
    echo "tmux new -s llm_research"
    echo ""
    echo "python src/main.py run --category all \\"
    echo "  --models openrouter/anthropic/claude-3.5-sonnet \\"
    echo "  --models openrouter/openai/gpt-4o \\"
    echo "  --models openrouter/google/gemini-2.5-pro \\"
    echo "  --models openrouter/meta-llama/llama-3.3-70b \\"
    echo "  --models openrouter/x-ai/grok-3-mini \\"
    echo "  --models openrouter/deepseek/deepseek-v3 \\"
    echo "  --parallel --max-concurrent=5"
    echo ""
    echo "# Detach de tmux: Ctrl+B, luego D"
    echo "# Reattach: tmux attach -t llm_research"
    echo ""
fi
