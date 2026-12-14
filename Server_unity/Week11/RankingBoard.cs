// RankingBoard.cs
// GET /api/ranking を呼び出し、順位ごとの行（プレハブ）を生成して表示する
using System;
using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.Networking;
using UnityEngine.UI;

public class RankingBoard : MonoBehaviour
{
    [SerializeField] private string baseUrl = "http://172.25.21.149:5000/api/ranking";
    [SerializeField] private int limit = 10;
    [SerializeField] private RectTransform listContent;    // ScrollViewのContent
    [SerializeField] private TMP_Text rowPrefab;           // 1行分のプレハブ（TMP_Text付き）
    [SerializeField] private TMP_Text statusText;          // 件数やエラーを表示
    [SerializeField] private TMP_InputField myNameField;   // 自分の名前（ハイライト用。任意）
    [SerializeField] private Button fetchButton;

    [SerializeField] private ApiKeyConfig apiKeyConfig;     // 第11週：APIキーの設定 ScriptableObject

    private bool isFetching = false;
    private readonly List<TMP_Text> rows = new List<TMP_Text>();

    [Serializable]
    private class ErrorBody
    {
        public string result;
        public string message;
    }

    // ボタンのOnClick、およびScoreClient.onRegisteredから呼ぶ
    public void OnFetchClicked()
    {
        if (isFetching)
        {
            return;
        }

        StartCoroutine(FetchRanking());
    }

    private IEnumerator FetchRanking()
    {
        // 第11週：APIキーの設定がされていない場合は取得しない
        if (apiKeyConfig == null || string.IsNullOrWhiteSpace(apiKeyConfig.ApiKey))
        {
            ShowError("APIキー設定AssetをInspectorで割り当ててください。");
            yield break;
        }

        isFetching = true;
        SetButtonInteractable(false);
        SetStatus("取得中...", Color.white);

        using (UnityWebRequest request = UnityWebRequest.Get($"{baseUrl}?limit={limit}"))
        {
            request.SetRequestHeader("X-API-Key", apiKeyConfig.ApiKey); // 第11週：APIキーをヘッダに追加
            request.timeout = 10;
            yield return request.SendWebRequest();

            HandleResponse(request);
        }

        isFetching = false;
        SetButtonInteractable(true);
    }

    private void HandleResponse(UnityWebRequest request)
    {
        if (request.result == UnityWebRequest.Result.ConnectionError)
        {
            ShowError("サーバーに接続できません。サーバーの起動とIPアドレスを確認してください。");
            return;
        }

        if (request.result == UnityWebRequest.Result.ProtocolError)
        {
            ShowError($"エラー({request.responseCode}): {ReadErrorMessage(request)}");
            return;
        }

        if (request.result != UnityWebRequest.Result.Success)
        {
            ShowError("予期しないエラー: " + request.error);
            return;
        }

        ScoreListResponse response;
        try
        {
            response = JsonUtility.FromJson<ScoreListResponse>(request.downloadHandler.text);
        }
        catch (ArgumentException e)
        {
            ShowError("JSONの形式が不正です: " + e.Message);
            return;
        }

        if (response == null || response.scores == null)
        {
            ShowError("想定した形式のデータではありません。");
            return;
        }

        BuildRows(response.scores);
        SetStatus($"登録件数: {response.total}件（表示: {response.scores.Count}件）", Color.white);
    }

    // 既存の行を消してから、受け取ったデータの数だけ行を生成する
    private void BuildRows(List<ScoreItem> scores)
    {
        ClearRows();

        if (scores.Count == 0)
        {
            SetStatus("まだスコアが登録されていません。", Color.white);
            return;
        }

        string me = myNameField != null ? myNameField.text.Trim() : "";

        foreach (ScoreItem item in scores)
        {
            TMP_Text row = Instantiate(rowPrefab, listContent);
            row.text = $"{item.rank,3}位   {item.name}   :   {item.score}";

            // 上位3名は金色
            if (item.rank <= 3)
            {
                row.color = new Color(1f, 0.84f, 0f);
            }

            // 自分の名前は太字・下線で強調（名前が一致した行だけ）
            if (me.Length > 0 && item.name == me)
            {
                row.fontStyle = FontStyles.Bold | FontStyles.Underline;
            }

            rows.Add(row);
        }
    }

    private void ClearRows()
    {
        foreach (TMP_Text row in rows)
        {
            if (row != null)
            {
                Destroy(row.gameObject);
            }
        }
        rows.Clear();
    }

    private void ShowError(string message)
    {
        ClearRows();
        SetStatus(message, Color.red);
    }

    private string ReadErrorMessage(UnityWebRequest request)
    {
        try
        {
            ErrorBody body = JsonUtility.FromJson<ErrorBody>(request.downloadHandler.text);
            if (body != null && !string.IsNullOrEmpty(body.message))
            {
                return body.message;
            }
        }
        catch (ArgumentException)
        {
            // JSONとして読めない場合は下のメッセージを使う
        }
        return request.error;
    }

    private void SetStatus(string message, Color color)
    {
        if (statusText != null)
        {
            statusText.text = message;
            statusText.color = color;
        }
    }

    private void SetButtonInteractable(bool value)
    {
        if (fetchButton != null)
        {
            fetchButton.interactable = value;
        }
    }
}
