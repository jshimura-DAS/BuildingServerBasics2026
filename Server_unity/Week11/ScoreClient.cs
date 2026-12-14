// ScoreClient.cs（第10週版）
using System;
using System.Collections;
using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.Networking;
using UnityEngine.UI;

public class ScoreClient : MonoBehaviour
{
    // 形式の検証（サーバーの①と同じ範囲）。ソフトリミットはUnityに書かない
    private const int NameMaxLength = 20;
    private const int ScoreMin = 0;
    private const int ScoreHardMax = 999999;

    [SerializeField] private string url = "http://172.25.21.149:5000/api/scores";
    [SerializeField] private TMP_InputField nameField;
    [SerializeField] private TMP_InputField scoreField;
    [SerializeField] private TMP_Text resultText;
    [SerializeField] private Button submitButton;
    [SerializeField] private float cooldownSeconds = 3f;            // 通常の送信後の待ち時間
    [SerializeField] private float rateLimitCooldownSeconds = 10f;  // 429を受けたときの待ち時間

    [SerializeField] private ApiKeyConfig apiKeyConfig; // 第11週：APIキーの設定 ScriptableObject

    // 登録が成功したときに呼ばれる（第09週：ランキングの更新に使用）
    public UnityEvent onRegistered = new UnityEvent();

    private bool isSending = false;

    [Serializable]
    private class ScoreRequest
    {
        public string name;
        public int score;
    }

    [Serializable]
    private class ScoreResponse
    {
        public string result;
        public string code;      // 第10週：判定用のエラーコード
        public int id;
        public string name;
        public int score;
        public string message;
    }

    // ボタンのOnClickから呼ぶ
    public void OnSubmitClicked()
    {
        if (isSending)
        {
            return;
        }

        // 入力の形式チェック（送信前に確認する。サーバーの判定が最終）
        string playerName = nameField.text.Trim();
        if (playerName.Length < 1 || playerName.Length > NameMaxLength)
        {
            resultText.text = $"nameは1〜{NameMaxLength}文字で入力してください。";
            return;
        }

        if (!int.TryParse(scoreField.text, out int score))
        {
            resultText.text = "scoreは整数で入力してください。";
            return;
        }

        if (score < ScoreMin || score > ScoreHardMax)
        {
            resultText.text = $"scoreは{ScoreMin}〜{ScoreHardMax}の範囲で入力してください。";
            return;
        }

        StartCoroutine(PostScore(playerName, score));
    }

    private IEnumerator PostScore(string playerName, int score)
    {
        // 第11週：APIキーの設定がされていない場合は送信しない
        if (apiKeyConfig == null || string.IsNullOrWhiteSpace(apiKeyConfig.ApiKey))
        {
            resultText.text = "APIキー設定AssetをInspectorで割り当ててください。";
            yield break;
        }

        isSending = true;
        SetSubmitInteractable(false);
        resultText.text = "送信中...";

        string json = JsonUtility.ToJson(new ScoreRequest { name = playerName, score = score });
        byte[] body = Encoding.UTF8.GetBytes(json);

        float wait;
        using (UnityWebRequest request = new UnityWebRequest(url, UnityWebRequest.kHttpVerbPOST))
        {
            request.uploadHandler = new UploadHandlerRaw(body);
            request.downloadHandler = new DownloadHandlerBuffer();
            request.SetRequestHeader("Content-Type", "application/json");
            request.SetRequestHeader("X-API-Key", apiKeyConfig.ApiKey);     // 第11週：APIキーをヘッダに追加
            request.timeout = 10;

            yield return request.SendWebRequest();

            wait = HandleResponse(request);
        }

        isSending = false;

        // 冷却時間の後に、ボタンを押せる状態に戻す
        yield return new WaitForSeconds(wait);
        SetSubmitInteractable(true);
    }

    // 結果を表示し、次に送信できるまでの待ち時間（秒）を返す
    private float HandleResponse(UnityWebRequest request)
    {
        // 通信自体の失敗（接続できない・タイムアウトなど）
        if (request.result == UnityWebRequest.Result.ConnectionError)
        {
            resultText.text = "サーバーに接続できません。サーバーの起動とIPアドレスを確認してください。";
            return cooldownSeconds;
        }

        // JSONとして読めない応答（HTMLのエラーページなど）でも止まらない
        ScoreResponse response = ParseResponse(request.downloadHandler.text);

        // HTTPエラー（4xx / 5xx）
        if (request.result == UnityWebRequest.Result.ProtocolError)
        {
            // 429：レート制限。専用の案内にして、長めに待たせる
            if (request.responseCode == 429)
            {
                resultText.text = "送信が多すぎます。しばらく待ってから再度送信してください。";
                return rateLimitCooldownSeconds;
            }

            if (response != null && !string.IsNullOrEmpty(response.message))
            {
                string code = response.code ?? "";
                resultText.text = $"エラー({request.responseCode} {code}): {response.message}";
            }
            else
            {
                resultText.text = $"サーバーから想定外の応答がありました（HTTP {request.responseCode}）";
            }
            return cooldownSeconds;
        }

        if (request.result == UnityWebRequest.Result.Success && response != null)
        {
            resultText.text = $"登録成功: id={response.id}, name={response.name}, score={response.score}";
            onRegistered?.Invoke();   // 第09週：登録成功時にUnityEventを発火
            return cooldownSeconds;
        }

        resultText.text = "予期しないエラー: " + request.error;
        return cooldownSeconds;
    }

    // JSONの解析。失敗した場合はnullを返す（例外で処理を止めない）
    private ScoreResponse ParseResponse(string json)
    {
        try
        {
            return JsonUtility.FromJson<ScoreResponse>(json);
        }
        catch (ArgumentException)
        {
            return null;
        }
    }

    // submitButtonが未設定でも例外にしない（シーンへの設定漏れに備える）
    private void SetSubmitInteractable(bool value)
    {
        if (submitButton != null)
        {
            submitButton.interactable = value;
        }
    }
}